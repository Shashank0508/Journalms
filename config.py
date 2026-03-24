import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'change-this-secret-key-in-production-2024'
    SQLALCHEMY_DATABASE_URI = (
        os.environ.get('DATABASE_URL') or
        'sqlite:///' + os.path.join(BASE_DIR, 'instance', 'journal.db')
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB
    ALLOWED_EXTENSIONS = {'pdf'}
    WTF_CSRF_ENABLED = True

    # Predefined admin credentials (seeded on first run)
    ADMIN_EMAIL = 'admin@journal.com'
    ADMIN_PASSWORD = 'Admin@123'
    ADMIN_NAME = 'System Admin'

    PAPERS_PER_PAGE = 10
