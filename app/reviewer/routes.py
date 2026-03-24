import logging
from flask import (render_template, redirect, url_for, flash,
                   request, current_app, abort, send_from_directory)
from flask_login import login_required, current_user
from app.reviewer import bp
from app.reviewer.forms import ReviewForm
from app.extensions import db
from app.models import Paper, Review, Assignment
from app.utils import reviewer_required

logger = logging.getLogger(__name__)


@bp.route('/dashboard')
@login_required
@reviewer_required
def dashboard():
    total_assigned = (Assignment.query
                      .filter_by(reviewer_id=current_user.id, is_active=True)
                      .count())
    reviewed_paper_ids = (db.session.query(Review.paper_id)
                          .filter_by(reviewer_id=current_user.id)
                          .subquery())
    pending = (Assignment.query
               .filter_by(reviewer_id=current_user.id, is_active=True)
               .filter(~Assignment.paper_id.in_(reviewed_paper_ids))
               .count())
    completed = (Review.query
                 .filter_by(reviewer_id=current_user.id)
                 .count())

    recent_assignments = (Assignment.query
                          .filter_by(reviewer_id=current_user.id, is_active=True)
                          .order_by(Assignment.assigned_at.desc())
                          .limit(5)
                          .all())

    return render_template('reviewer/dashboard.html',
                           total_assigned=total_assigned,
                           pending=pending,
                           completed=completed,
                           recent_assignments=recent_assignments)


@bp.route('/assigned')
@login_required
@reviewer_required
def assigned_papers():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()
    filter_status = request.args.get('filter', 'pending')

    reviewed_paper_ids = [
        r.paper_id for r in Review.query.filter_by(reviewer_id=current_user.id).all()
    ]

    query = (Assignment.query
             .filter_by(reviewer_id=current_user.id, is_active=True)
             .join(Paper, Assignment.paper_id == Paper.id))

    if search:
        query = query.filter(
            Paper.title.ilike(f'%{search}%') |
            Paper.keywords.ilike(f'%{search}%')
        )

    if filter_status == 'pending':
        query = query.filter(~Assignment.paper_id.in_(reviewed_paper_ids))
    elif filter_status == 'completed':
        query = query.filter(Assignment.paper_id.in_(reviewed_paper_ids))

    assignments = query.order_by(Assignment.assigned_at.desc()).paginate(
        page=page,
        per_page=current_app.config['PAPERS_PER_PAGE'],
        error_out=False
    )

    return render_template('reviewer/assigned_papers.html',
                           assignments=assignments,
                           reviewed_paper_ids=reviewed_paper_ids,
                           search=search,
                           filter_status=filter_status)


@bp.route('/papers/<int:paper_id>/review', methods=['GET', 'POST'])
@login_required
@reviewer_required
def review_paper(paper_id):
    # Verify this reviewer is assigned to the paper
    assignment = Assignment.query.filter_by(
        paper_id=paper_id,
        reviewer_id=current_user.id,
        is_active=True
    ).first_or_404()

    paper = Paper.query.get_or_404(paper_id)

    # Check if already reviewed
    existing_review = Review.query.filter_by(
        paper_id=paper_id,
        reviewer_id=current_user.id
    ).first()

    form = ReviewForm(obj=existing_review)
    if form.validate_on_submit():
        decision = form.decision.data

        if existing_review:
            existing_review.comments = form.comments.data.strip()
            existing_review.decision = decision
            flash('Review updated successfully.', 'success')
        else:
            review = Review(
                paper_id=paper_id,
                reviewer_id=current_user.id,
                comments=form.comments.data.strip(),
                decision=decision,
            )
            db.session.add(review)
            flash('Review submitted successfully.', 'success')

        # Auto-update paper status based on reviewer decision
        if decision == 'Accept':
            paper.status = 'Accepted'
        elif decision == 'Reject':
            paper.status = 'Rejected'
        else:
            # Minor Revision / Major Revision — keep Under Review
            paper.status = 'Under Review'

        db.session.commit()
        logger.info(f'Review submitted for paper {paper_id} by {current_user.email}: {decision}')
        logger.info(f'[EMAIL SIMULATION] Status update "{paper.status}" sent to {paper.author.email}')
        return redirect(url_for('reviewer.assigned_papers'))

    return render_template('reviewer/review_paper.html',
                           paper=paper,
                           form=form,
                           existing_review=existing_review)


@bp.route('/papers/<int:paper_id>/download')
@login_required
@reviewer_required
def download_paper(paper_id):
    assignment = Assignment.query.filter_by(
        paper_id=paper_id,
        reviewer_id=current_user.id,
        is_active=True
    ).first_or_404()
    paper = Paper.query.get_or_404(paper_id)
    upload_folder = current_app.config['UPLOAD_FOLDER']
    return send_from_directory(upload_folder, paper.file_path, as_attachment=True)


@bp.route('/history')
@login_required
@reviewer_required
def review_history():
    page = request.args.get('page', 1, type=int)
    reviews = (Review.query
               .filter_by(reviewer_id=current_user.id)
               .order_by(Review.submitted_at.desc())
               .paginate(page=page,
                         per_page=current_app.config['PAPERS_PER_PAGE'],
                         error_out=False))
    return render_template('reviewer/review_history.html', reviews=reviews)
