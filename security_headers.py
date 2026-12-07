
import os

from flask import current_app, request


HSTS_PRODUCTION_HEADER = "max-age=31536000; includeSubDomains"


def apply_security_headers(response):
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self'; "
        "style-src 'self'; "
        "img-src 'self' data:; "
        "font-src 'self'; "
        "connect-src 'self'; "
        "object-src 'none'; "
        "frame-src 'none'; "
        "frame-ancestors 'none'; "
        "base-uri 'self'; "
        "form-action 'self'"
    )

    response.headers["X-Frame-Options"] = "DENY"

    response.headers["X-Content-Type-Options"] = "nosniff"

    response.headers["Referrer-Policy"] = "no-referrer"

    response.headers["Permissions-Policy"] = (
        "camera=(), microphone=(), geolocation=()"
    )

    env_name = (
        current_app.config.get("APP_ENVIRONMENT")
        or os.environ.get("FLASK_ENV")
        or os.environ.get("APP_ENV")
        or "development"
    ).strip().lower()
    is_production = (env_name == "production")
    hsts_enabled = current_app.config.get(
        "SECURITY_HSTS_ENABLED", False
    )

    if is_production or request.is_secure or hsts_enabled:
        default_hsts = (
            "max-age=86400"
            if (
                hsts_enabled
                and not is_production
                and "SECURITY_HSTS_VALUE" not in current_app.config
            )
            else HSTS_PRODUCTION_HEADER
        )
        response.headers["Strict-Transport-Security"] = (
            current_app.config.get(
                "SECURITY_HSTS_VALUE",
                default_hsts
            )
        )

    if request.endpoint != "static":
        response.headers["Cache-Control"] = "no-store"

    return response
