import os
import logging
from werkzeug.utils import secure_filename
from flask import (render_template, redirect, url_for, flash,
                   request, current_app, abort, send_from_directory)
from flask_login import login_required, current_user
from app.author import bp
from app.author.forms import PaperSubmissionForm
from app.extensions import db
from app.models import Paper, Review, Assignment, User
from app.utils import author_required

logger = logging.getLogger(__name__)


@bp.route('/dashboard')
@login_required
@author_required
def dashboard():
    total = Paper.query.filter_by(author_id=current_user.id).count()
    submitted = Paper.query.filter_by(author_id=current_user.id, status='Submitted').count()
    under_review = Paper.query.filter_by(author_id=current_user.id, status='Under Review').count()
    accepted = Paper.query.filter_by(author_id=current_user.id, status='Accepted').count()
    rejected = Paper.query.filter_by(author_id=current_user.id, status='Rejected').count()

    recent_papers = (Paper.query
                     .filter_by(author_id=current_user.id)
                     .order_by(Paper.submitted_at.desc())
                     .limit(5)
                     .all())

    return render_template('author/dashboard.html',
                           total=total,
                           submitted=submitted,
                           under_review=under_review,
                           accepted=accepted,
                           rejected=rejected,
                           recent_papers=recent_papers)


@bp.route('/submit', methods=['GET', 'POST'])
@login_required
@author_required
def submit_paper():
    form = PaperSubmissionForm()
    if form.validate_on_submit():
        file = form.paper_file.data
        filename = secure_filename(file.filename)
        # Make filename unique: userid_timestamp_originalname
        import time
        unique_filename = f"{current_user.id}_{int(time.time())}_{filename}"
        upload_folder = current_app.config['UPLOAD_FOLDER']
        file_path = os.path.join(upload_folder, unique_filename)
        file.save(file_path)

        paper = Paper(
            title=form.title.data.strip(),
            abstract=form.abstract.data.strip(),
            keywords=form.keywords.data.strip(),
            file_path=unique_filename,
            status='Submitted',
            author_id=current_user.id,
        )
        db.session.add(paper)
        db.session.flush()  # get paper.id before commit

        # Auto-assign all active reviewers to this paper
        reviewers = User.query.filter_by(role='reviewer', is_active=True).all()
        for reviewer in reviewers:
            assignment = Assignment(paper_id=paper.id, reviewer_id=reviewer.id, is_active=True)
            db.session.add(assignment)
        if reviewers:
            paper.status = 'Under Review'

        db.session.commit()

        logger.info(f'Paper submitted: "{paper.title}" by {current_user.email}')
        logger.info(f'[EMAIL SIMULATION] Submission confirmation sent to {current_user.email}')
        for reviewer in reviewers:
            logger.info(f'[EMAIL SIMULATION] Review assignment sent to {reviewer.email}')
        flash('Your paper has been submitted successfully!', 'success')
        return redirect(url_for('author.my_papers'))

    return render_template('author/submit_paper.html', form=form)


@bp.route('/papers')
@login_required
@author_required
def my_papers():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()
    status_filter = request.args.get('status', '').strip()

    query = Paper.query.filter_by(author_id=current_user.id)

    if search:
        query = query.filter(
            Paper.title.ilike(f'%{search}%') |
            Paper.keywords.ilike(f'%{search}%')
        )
    if status_filter:
        query = query.filter_by(status=status_filter)

    papers = (query.order_by(Paper.submitted_at.desc())
              .paginate(page=page,
                        per_page=current_app.config['PAPERS_PER_PAGE'],
                        error_out=False))

    return render_template('author/my_papers.html',
                           papers=papers,
                           search=search,
                           status_filter=status_filter)


@bp.route('/papers/<int:paper_id>')
@login_required
@author_required
def paper_detail(paper_id):
    paper = Paper.query.get_or_404(paper_id)
    if paper.author_id != current_user.id:
        abort(403)

    reviews = Review.query.filter_by(paper_id=paper_id).all()
    return render_template('author/paper_detail.html', paper=paper, reviews=reviews)


@bp.route('/papers/<int:paper_id>/download')
@login_required
@author_required
def download_paper(paper_id):
    paper = Paper.query.get_or_404(paper_id)
    if paper.author_id != current_user.id:
        abort(403)
    upload_folder = current_app.config['UPLOAD_FOLDER']
    return send_from_directory(upload_folder, paper.file_path, as_attachment=True)


@bp.route('/papers/<int:paper_id>/resubmit', methods=['GET', 'POST'])
@login_required
@author_required
def resubmit_paper(paper_id):
    import time as _time
    from werkzeug.utils import secure_filename
    from app.author.forms import PaperSubmissionForm

    paper = Paper.query.get_or_404(paper_id)
    if paper.author_id != current_user.id:
        abort(403)

    # Only allow resubmit when there is a revision decision
    revision_decisions = {'Minor Revision', 'Major Revision'}
    reviews = Review.query.filter_by(paper_id=paper_id).all()
    has_revision = any(r.decision in revision_decisions for r in reviews)
    if not has_revision:
        flash('Resubmission is only allowed when a reviewer has requested a revision.', 'warning')
        return redirect(url_for('author.paper_detail', paper_id=paper_id))

    form = PaperSubmissionForm(obj=paper)
    if form.validate_on_submit():
        # Remove old file
        old_path = os.path.join(current_app.config['UPLOAD_FOLDER'], paper.file_path)
        if os.path.exists(old_path):
            os.remove(old_path)

        # Save new file
        file = form.paper_file.data
        filename = secure_filename(file.filename)
        unique_filename = f"{current_user.id}_{int(_time.time())}_{filename}"
        file.save(os.path.join(current_app.config['UPLOAD_FOLDER'], unique_filename))

        # Update paper fields
        paper.title = form.title.data.strip()
        paper.abstract = form.abstract.data.strip()
        paper.keywords = form.keywords.data.strip()
        paper.file_path = unique_filename
        paper.status = 'Under Review'

        # Clear old reviews so reviewers can submit fresh
        for r in reviews:
            db.session.delete(r)

        db.session.commit()
        logger.info(f'Paper #{paper_id} resubmitted by {current_user.email}')
        logger.info(f'[EMAIL SIMULATION] Resubmission notification sent to assigned reviewers')
        flash('Paper resubmitted successfully! Reviewers have been notified.', 'success')
        return redirect(url_for('author.paper_detail', paper_id=paper_id))

    # Pre-fill form
    form.title.data = paper.title
    form.abstract.data = paper.abstract
    form.keywords.data = paper.keywords

    return render_template('author/resubmit_paper.html', form=form, paper=paper)
