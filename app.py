
import os

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    g
)

from flask_wtf.csrf import CSRFProtect, CSRFError
from werkzeug.middleware.proxy_fix import ProxyFix

from auth import auth_bp, login_required
from learning import learning_bp
from news import news_bp
from database import init_app
from rate_limit import check_auth_rate_limit
from security_headers import apply_security_headers


app = Flask(__name__)


def get_environment_name():
    env_value = (
        os.environ.get("FLASK_ENV")
        or os.environ.get("APP_ENV")
        or "development"
    )
    return env_value.strip().lower()


def configure_app(target_app=app):
    base_wsgi_app = getattr(
        target_app,
        "_base_wsgi_app",
        target_app.wsgi_app
    )
    target_app._base_wsgi_app = base_wsgi_app

    env_name = get_environment_name()
    prod_mode = (env_name == "production")

    target_app.config["APP_ENVIRONMENT"] = env_name
    target_app.config["SECRET_KEY"] = os.environ["SECRET_KEY"]
    target_app.debug = not prod_mode
    target_app.config["DEBUG"] = not prod_mode

    target_app.config["SESSION_COOKIE_HTTPONLY"] = True
    target_app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    target_app.config["SESSION_COOKIE_SECURE"] = prod_mode

    target_app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024
    target_app.config["MAX_FORM_MEMORY_SIZE"] = 128 * 1024
    target_app.config["MAX_FORM_PARTS"] = 100

    if prod_mode:
        if len(target_app.config["SECRET_KEY"]) < 32:
            raise RuntimeError(
                "Production SECRET_KEY must contain "
                "at least 32 characters."
            )

    target_app.config["AUTH_RATE_LIMIT_ENABLED"] = prod_mode
    target_app.config["TRUST_PYTHONANYWHERE_PROXY"] = False
    target_app.config["SECURITY_HSTS_ENABLED"] = prod_mode
    target_app.config["SECURITY_HSTS_VALUE"] = (
        "max-age=31536000; includeSubDomains"
    )

    if prod_mode:
        target_app.wsgi_app = ProxyFix(
            base_wsgi_app,
            x_for=1,
            x_proto=1,
            x_host=1,
            x_prefix=1
        )
    else:
        target_app.wsgi_app = base_wsgi_app

    return prod_mode


is_production = configure_app(app)

csrf = CSRFProtect(app)

app.before_request(check_auth_rate_limit)
app.after_request(apply_security_headers)

init_app(app)

app.register_blueprint(auth_bp)
app.register_blueprint(learning_bp)
app.register_blueprint(news_bp)


@app.before_request
def protect_modules():
    protected_modules = ("learning", "news")

    if (
        request.blueprint in protected_modules
        and g.user is None
    ):
        flash(
            "Please log in to continue.",
            "error"
        )

        return redirect(url_for("auth.login"))


@app.route("/")
@login_required
def dashboard():
    return render_template("dashboard.html")

@app.route("/privacy")
def privacy():
    return render_template("privacy.html")

@app.errorhandler(403)
def forbidden(error):
    return render_template(
        "error.html",
        error_code=403,
        error_title="Access Denied",
        error_message="You do not have permission to access this page."
    ), 403


@app.errorhandler(CSRFError)
def handle_csrf_error(error):
    return render_template(
        "error.html",
        error_code=400,
        error_title="Invalid Request",
        error_message="Please return to the previous page, refresh it, and try again."
    ), 400


if __name__ == "__main__":
    app.run(debug=(get_environment_name() != "production"))
