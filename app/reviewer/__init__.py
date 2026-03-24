from flask import Blueprint

bp = Blueprint('reviewer', __name__, template_folder='../templates/reviewer')

from app.reviewer import routes  # noqa: F401, E402
