from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db, login_manager


class User(UserMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # 'author', 'reviewer', 'admin'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)

    papers = db.relationship('Paper', foreign_keys='Paper.author_id',
                             backref='author', lazy='dynamic', cascade='all, delete-orphan')
    reviews = db.relationship('Review', foreign_keys='Review.reviewer_id',
                              backref='reviewer', lazy='dynamic', cascade='all, delete-orphan')
    assignments = db.relationship('Assignment', foreign_keys='Assignment.reviewer_id',
                                  backref='reviewer', lazy='dynamic', cascade='all, delete-orphan')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def is_author(self):
        return self.role == 'author'

    def is_reviewer(self):
        return self.role == 'reviewer'

    def is_admin(self):
        return self.role == 'admin'

    def __repr__(self):
        return f'<User {self.email} ({self.role})>'


class Paper(db.Model):
    __tablename__ = 'papers'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(300), nullable=False)
    abstract = db.Column(db.Text, nullable=False)
    keywords = db.Column(db.String(500), nullable=False)
    file_path = db.Column(db.String(300), nullable=False)
    status = db.Column(db.String(30), nullable=False, default='Submitted')
    # Statuses: Submitted, Under Review, Accepted, Rejected
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    reviews = db.relationship('Review', backref='paper', lazy='dynamic',
                              cascade='all, delete-orphan')
    assignments = db.relationship('Assignment', backref='paper', lazy='dynamic',
                                  cascade='all, delete-orphan')

    def get_status_badge(self):
        badges = {
            'Submitted': 'primary',
            'Under Review': 'warning',
            'Accepted': 'success',
            'Rejected': 'danger',
        }
        return badges.get(self.status, 'secondary')

    def __repr__(self):
        return f'<Paper {self.title[:50]} ({self.status})>'


class Review(db.Model):
    __tablename__ = 'reviews'

    id = db.Column(db.Integer, primary_key=True)
    paper_id = db.Column(db.Integer, db.ForeignKey('papers.id'), nullable=False)
    reviewer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    comments = db.Column(db.Text, nullable=False)
    decision = db.Column(db.String(30), nullable=False)
    # Decisions: Accept, Reject, Major Revision, Minor Revision
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<Review paper={self.paper_id} by={self.reviewer_id} decision={self.decision}>'


class Assignment(db.Model):
    __tablename__ = 'assignments'

    id = db.Column(db.Integer, primary_key=True)
    paper_id = db.Column(db.Integer, db.ForeignKey('papers.id'), nullable=False)
    reviewer_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    assigned_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)

    __table_args__ = (
        db.UniqueConstraint('paper_id', 'reviewer_id', name='unique_assignment'),
    )

    def __repr__(self):
        return f'<Assignment paper={self.paper_id} reviewer={self.reviewer_id}>'


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))
