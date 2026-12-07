"""Persistent sliding-window limits for authentication requests."""
import hashlib
import hmac
import ipaddress
import math
from time import time

from flask import current_app, request, render_template, make_response
from database import get_db


policies = {
    "auth.login": ((5, 60), (30, 3600)),
    "auth.register": ((5, 3600),),
}


def client_key():
    address = request.remote_addr or "unknown"
    if current_app.config.get("TRUST_PYTHONANYWHERE_PROXY"):
        address = request.headers.get("X-Real-IP", "unknown")
    try:
        parsed = ipaddress.ip_address(address)
        if isinstance(parsed, ipaddress.IPv6Address) and parsed.ipv4_mapped:
            parsed = parsed.ipv4_mapped
        address = str(parsed)
    except ValueError:
        address = "unknown"
    secret = current_app.config["SECRET_KEY"]
    if isinstance(secret, str):
        secret = secret.encode("utf-8")
    return hmac.new(secret, address.encode("utf-8"), hashlib.sha256).hexdigest()


def check_auth_rate_limit():
    if not current_app.config.get("AUTH_RATE_LIMIT_ENABLED", False):
        return None
    endpoint = request.endpoint
    if request.method != "POST" or endpoint not in policies:
        return None

    db = get_db()
    key = client_key()
    retry_after = 0
    try:
        db.execute("BEGIN IMMEDIATE")
        now = time()
        db.execute("""CREATE TABLE IF NOT EXISTS auth_attempts (
            client_key TEXT NOT NULL,
            endpoint TEXT NOT NULL,
            attempted_at REAL NOT NULL
        )""")
        db.execute("""CREATE INDEX IF NOT EXISTS auth_attempts_lookup
            ON auth_attempts (client_key, endpoint, attempted_at)""")
        db.execute("""CREATE INDEX IF NOT EXISTS auth_attempts_expiry
            ON auth_attempts (attempted_at)""")
        db.execute("DELETE FROM auth_attempts WHERE attempted_at <= ?", (now - 3600,))
        for limit, seconds in policies[endpoint]:
            rows = db.execute("""SELECT attempted_at FROM auth_attempts
                WHERE client_key = ? AND endpoint = ? AND attempted_at > ?
                ORDER BY attempted_at""", (key, endpoint, now - seconds)).fetchall()
            if len(rows) >= limit:
                retry_after = max(retry_after, math.ceil(rows[len(rows)-limit][0] + seconds - now))
        if not retry_after:
            db.execute("INSERT INTO auth_attempts VALUES (?, ?, ?)", (key, endpoint, now))
        db.commit()
    except Exception:
        db.rollback()
        raise

    if retry_after:
        minutes = max(1, math.ceil(retry_after / 60))
        response = make_response(render_template(
            "error.html", error_code=429, error_title="Too Many Attempts",
            error_message=f"Please wait about {minutes} minute(s) before trying again."
        ), 429)
        response.headers["Retry-After"] = str(retry_after)
        response.headers["Cache-Control"] = "no-store"
        return response
    return None
