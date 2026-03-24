import os
import logging
from flask import Flask, render_template
from config import Config
from app.extensions import db, login_manager, csrf


def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    # Ensure upload and instance folders exist
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(app.instance_path, exist_ok=True)

    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    # Register blueprints
    from app.auth import bp as auth_bp
    app.register_blueprint(auth_bp, url_prefix='/auth')

    from app.author import bp as author_bp
    app.register_blueprint(author_bp, url_prefix='/author')

    from app.reviewer import bp as reviewer_bp
    app.register_blueprint(reviewer_bp, url_prefix='/reviewer')

    from app.admin import bp as admin_bp
    app.register_blueprint(admin_bp, url_prefix='/admin')

    from app.profile import bp as profile_bp
    app.register_blueprint(profile_bp, url_prefix='/profile')

    # Root route — redirect based on role
    from flask import redirect, url_for
    from flask_login import current_user

    @app.route('/')
    def index():
        if current_user.is_authenticated:
            if current_user.role == 'admin':
                return redirect(url_for('admin.dashboard'))
            elif current_user.role == 'reviewer':
                return redirect(url_for('reviewer.dashboard'))
            else:
                return redirect(url_for('author.dashboard'))
        return redirect(url_for('auth.login'))

    # Error handlers
    @app.errorhandler(404)
    def not_found(e):
        return render_template('errors/404.html'), 404

    @app.errorhandler(403)
    def forbidden(e):
        return render_template('errors/403.html'), 403

    @app.errorhandler(413)
    def too_large(e):
        from flask import flash
        flash('File too large. Maximum size is 16 MB.', 'danger')
        from flask import request
        return redirect(request.referrer or url_for('auth.login')), 413

    # Create tables and seed admin
    with app.app_context():
        db.create_all()
        _seed_admin(app)

    logging.basicConfig(level=logging.INFO)
    return app


def _seed_admin(app):
    from app.models import User
    admin_email = app.config['ADMIN_EMAIL']
    if not User.query.filter_by(email=admin_email).first():
        admin = User(
            name=app.config['ADMIN_NAME'],
            email=admin_email,
            role='admin',
        )
        admin.set_password(app.config['ADMIN_PASSWORD'])
        db.session.add(admin)
        db.session.commit()
        app.logger.info(f'Admin user seeded: {admin_email}')
