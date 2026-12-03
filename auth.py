
import sqlite3

from functools import wraps

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
    g,
    abort
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from database import get_db



auth_bp = Blueprint("auth", __name__)


@auth_bp.before_app_request
def load_logged_in_user():
    user_id = session.get("user_id")

    g.user = None

    if user_id is not None:
        db = get_db()

        g.user = db.execute(
            """
            SELECT id, username, role
            FROM users
            WHERE id = ?
            """,
            (user_id,)
        ).fetchone()

        if g.user is None:
            session.clear()

        else:
            session["username"] = g.user["username"]
            session["role"] = g.user["role"]


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.user is None:
            flash(
                "Please log in to continue.",
                "error"
            )

            return redirect(url_for("auth.login"))

        return view(*args, **kwargs)

    return wrapped_view


def admin_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.user is None:
            flash(
                "Please log in to continue.",
                "error"
            )

            return redirect(url_for("auth.login"))

        if g.user["role"] != "admin":
            abort(403)

        return view(*args, **kwargs)

    return wrapped_view


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if session.get("user_id") is not None:
        return redirect(url_for("dashboard"))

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


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id") is not None:
        return redirect(url_for("dashboard"))

    username = ""

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        db = get_db()

        user = db.execute(
            """
            SELECT id, username, password_hash, role
            FROM users
            WHERE username = ?
            """,
            (username,)
        ).fetchone()

        if (
            not username
            or not password
            or len(username) > 30
            or len(password) > 128
            or user is None
            or not check_password_hash(
                user["password_hash"],
                password
            )
        ):
            flash(
                "Invalid username or password.",
                "error"
            )

        else:
            session.clear()

            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]

            flash(
                "You have logged in successfully.",
                "success"
            )

            return redirect(url_for("dashboard"))

    return render_template(
        "login.html",
        username=username
    )


@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()

    flash(
        "You have logged out successfully.",
        "success"
    )

    return redirect(url_for("auth.login"))

