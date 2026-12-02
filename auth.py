
from flask import Blueprint

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login")
def login():
    return "Authentication module - Coming soon"


@auth_bp.route("/register")
def register():
    return "Registration module - Coming soon"
