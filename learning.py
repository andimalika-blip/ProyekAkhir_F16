
from flask import Blueprint

learning_bp = Blueprint(
    "learning",
    __name__,
    url_prefix="/learning"
)


@learning_bp.route("/")
def index():
    return "Learning Center - Coming soon"
