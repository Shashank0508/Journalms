import os
import logging
from flask import (render_template, redirect, url_for, flash,
                   request, current_app, abort, send_from_directory)
from flask_login import login_required, current_user
from sqlalchemy import func
from app.admin import bp
from app.admin.forms import AssignReviewerForm, UpdateStatusForm
from app.extensions import db
from app.models import User, Paper, Review, Assignment
from app.utils import admin_required

logger = logging.getLogger(__name__)


@bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    total_users = User.query.count()  # includes all roles
    total_authors = User.query.filter_by(role='author').count()
    total_reviewers = User.query.filter_by(role='reviewer').count()
    total_papers = Paper.query.count()
    submitted = Paper.query.filter_by(status='Submitted').count()
    under_review = Paper.query.filter_by(status='Under Review').count()
    accepted = Paper.query.filter_by(status='Accepted').count()
    rejected = Paper.query.filter_by(status='Rejected').count()
    total_reviews = Review.query.count()

    recent_papers = (Paper.query
                     .order_by(Paper.submitted_at.desc())
                     .limit(5)
                     .all())
    recent_users = (User.query
                    .order_by(User.created_at.desc())
                    .limit(5)
                    .all())

    return render_template('admin/dashboard.html',
                           total_users=total_users,
                           total_authors=total_authors,
                           total_reviewers=total_reviewers,
                           total_papers=total_papers,
                           submitted=submitted,
                           under_review=under_review,
                           accepted=accepted,
                           rejected=rejected,
                           total_reviews=total_reviews,
                           recent_papers=recent_papers,
                           recent_users=recent_users)


@bp.route('/papers')
@login_required
@admin_required
def papers():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()
    status_filter = request.args.get('status', '').strip()

    query = Paper.query

    if search:
        query = query.filter(
            Paper.title.ilike(f'%{search}%') |
            Paper.keywords.ilike(f'%{search}%') |
            Paper.abstract.ilike(f'%{search}%')
        )
    if status_filter:
        query = query.filter_by(status=status_filter)

    papers_list = (query.order_by(Paper.submitted_at.desc())
                   .paginate(page=page,
                             per_page=current_app.config['PAPERS_PER_PAGE'],
                             error_out=False))

    return render_template('admin/papers.html',
                           papers=papers_list,
                           search=search,
                           status_filter=status_filter)


@bp.route('/papers/<int:paper_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def paper_detail(paper_id):
    paper = Paper.query.get_or_404(paper_id)
    reviewers = User.query.filter_by(role='reviewer', is_active=True).all()
    assigned_reviewer_ids = [a.reviewer_id for a in
                             Assignment.query.filter_by(paper_id=paper_id, is_active=True).all()]
    reviews = Review.query.filter_by(paper_id=paper_id).all()

    assign_form = AssignReviewerForm()
    assign_form.reviewer_id.choices = [
        (r.id, r.name) for r in reviewers if r.id not in assigned_reviewer_ids
    ]

    status_form = UpdateStatusForm()
    status_form.status.data = paper.status

    return render_template('admin/paper_detail.html',
                           paper=paper,
                           assign_form=assign_form,
                           status_form=status_form,
                           reviews=reviews,
                           assigned_reviewer_ids=assigned_reviewer_ids,
                           reviewers=reviewers)


@bp.route('/papers/<int:paper_id>/assign', methods=['POST'])
@login_required
@admin_required
def assign_reviewer(paper_id):
    paper = Paper.query.get_or_404(paper_id)
    reviewers = User.query.filter_by(role='reviewer', is_active=True).all()
    assigned_reviewer_ids = [a.reviewer_id for a in
                             Assignment.query.filter_by(paper_id=paper_id, is_active=True).all()]
    assign_form = AssignReviewerForm()
    assign_form.reviewer_id.choices = [
        (r.id, r.name) for r in reviewers if r.id not in assigned_reviewer_ids
    ]

    if assign_form.validate_on_submit():
        reviewer_id = assign_form.reviewer_id.data
        existing = Assignment.query.filter_by(
            paper_id=paper_id, reviewer_id=reviewer_id
        ).first()
        if existing:
            existing.is_active = True
            flash('Reviewer re-activated for this paper.', 'info')
        else:
            assignment = Assignment(paper_id=paper_id, reviewer_id=reviewer_id)
            db.session.add(assignment)

        # Auto-set status to Under Review
        if paper.status == 'Submitted':
            paper.status = 'Under Review'

        db.session.commit()
        reviewer = User.query.get(reviewer_id)
        logger.info(f'[EMAIL SIMULATION] Assignment notification sent to {reviewer.email}')
        flash(f'Reviewer "{reviewer.name}" assigned successfully.', 'success')
    else:
        flash('Please select a valid reviewer.', 'danger')

    return redirect(url_for('admin.paper_detail', paper_id=paper_id))


@bp.route('/papers/<int:paper_id>/unassign/<int:reviewer_id>', methods=['POST'])
@login_required
@admin_required
def unassign_reviewer(paper_id, reviewer_id):
    assignment = Assignment.query.filter_by(
        paper_id=paper_id, reviewer_id=reviewer_id
    ).first_or_404()
    assignment.is_active = False
    db.session.commit()
    flash('Reviewer unassigned.', 'info')
    return redirect(url_for('admin.paper_detail', paper_id=paper_id))


@bp.route('/papers/<int:paper_id>/status', methods=['POST'])
@login_required
@admin_required
def update_status(paper_id):
    paper = Paper.query.get_or_404(paper_id)
    status_form = UpdateStatusForm()
    if status_form.validate_on_submit():
        old_status = paper.status
        paper.status = status_form.status.data
        db.session.commit()
        logger.info(f'[EMAIL SIMULATION] Status update "{paper.status}" sent to {paper.author.email}')
        flash(f'Status updated from "{old_status}" to "{paper.status}".', 'success')
    else:
        flash('Invalid status.', 'danger')
    return redirect(url_for('admin.paper_detail', paper_id=paper_id))


@bp.route('/papers/<int:paper_id>/download')
@login_required
@admin_required
def download_paper(paper_id):
    paper = Paper.query.get_or_404(paper_id)
    upload_folder = current_app.config['UPLOAD_FOLDER']
    return send_from_directory(upload_folder, paper.file_path, as_attachment=True)


@bp.route('/users')
@login_required
@admin_required
def users():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()
    role_filter = request.args.get('role', '').strip()

    query = User.query

    if search:
        query = query.filter(
            User.name.ilike(f'%{search}%') |
            User.email.ilike(f'%{search}%')
        )
    if role_filter:
        query = query.filter_by(role=role_filter)

    users_list = (query.order_by(User.created_at.desc())
                  .paginate(page=page,
                            per_page=current_app.config['PAPERS_PER_PAGE'],
                            error_out=False))

    return render_template('admin/users.html',
                           users=users_list,
                           search=search,
                           role_filter=role_filter)


@bp.route('/papers/<int:paper_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_paper(paper_id):
    paper = Paper.query.get_or_404(paper_id)
    # Delete the uploaded PDF file from disk
    file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], paper.file_path)
    if os.path.exists(file_path):
        os.remove(file_path)
    title = paper.title
    db.session.delete(paper)
    db.session.commit()
    logger.info(f'Paper "{title}" deleted by admin {current_user.email}')
    flash(f'Paper "{title[:60]}" has been permanently deleted.', 'success')
    return redirect(url_for('admin.papers'))


@bp.route('/users/<int:user_id>/toggle', methods=['POST'])
@login_required
@admin_required
def toggle_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.role == 'admin':
        flash('Cannot deactivate admin account.', 'danger')
        return redirect(url_for('admin.users'))
    user.is_active = not user.is_active
    db.session.commit()
    status = 'activated' if user.is_active else 'deactivated'
    flash(f'User "{user.name}" has been {status}.', 'success')
    return redirect(url_for('admin.users'))


@bp.route('/users/<int:user_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.role == 'admin':
        flash('Cannot delete admin account.', 'danger')
        return redirect(url_for('admin.users'))
    name = user.name
    # Delete all uploaded PDFs for this user's papers
    for paper in user.papers.all():
        file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], paper.file_path)
        if os.path.exists(file_path):
            os.remove(file_path)
    db.session.delete(user)
    db.session.commit()
    logger.info(f'User "{name}" deleted by admin {current_user.email}')
    flash(f'User "{name}" and all their data have been permanently deleted.', 'success')
    return redirect(url_for('admin.users'))
