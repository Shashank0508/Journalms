from flask import Blueprint

bp = Blueprint('author', __name__, template_folder='../templates/author')

from app.author import routes  # noqa: F401, E402
