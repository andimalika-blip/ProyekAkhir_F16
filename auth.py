
import sqlite3

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash
)

from werkzeug.security import generate_password_hash

from database import get_db


auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    username = ""

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get(
            "confirm_password", ""
        )

        error = None

        if not username:
            error = "Username is required."

        elif len(username) < 3:
            error = "Username must be at least 3 characters."

        elif len(username) > 30:
            error = "Username must not exceed 30 characters."

        elif not password:
            error = "Password is required."

        elif len(password) < 8:
            error = "Password must be at least 8 characters."

        elif len(password) > 128:
            error = "Password must not exceed 128 characters."

        elif password != confirm_password:
            error = "Passwords do not match."

        if error is None:
            db = get_db()

            existing_user = db.execute(
                "SELECT id FROM users WHERE username = ?",
                (username,)
            ).fetchone()

            if existing_user is not None:
                error = "Username is already taken."

            else:
                try:
                    db.execute(
                        """
                        INSERT INTO users
                            (username, password_hash, role)
                        VALUES (?, ?, ?)
                        """,
                        (
                            username,
                            generate_password_hash(password),
                            "user"
                        )
                    )

                    db.commit()

                except sqlite3.IntegrityError:
                    db.rollback()
                    error = "Username is already taken."

                else:
                    flash(
                        "Account created successfully. Please log in.",
                        "success"
                    )

                    return redirect(url_for("auth.login"))

        flash(error, "error")

    return render_template(
        "register.html",
        username=username
    )


@auth_bp.route("/login")
def login():
    return render_template("login.html")
