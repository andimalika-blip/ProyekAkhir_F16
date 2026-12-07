import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault(
    "SECRET_KEY",
    "temporary-production-config-test-secret-key"
)

from flask import request
from werkzeug.middleware.proxy_fix import ProxyFix

from app import app, configure_app
from database import init_db
from security_headers import HSTS_PRODUCTION_HEADER


PRODUCTION_TEST_SECRET = (
    "prod-secret-key-with-at-least-32-characters-for-testing"
)
DEV_TEST_SECRET = "dev-short-secret-key"


class ProductionConfigTests(unittest.TestCase):

    def setUp(self):
        original_config = dict(app.config)
        original_wsgi_app = app.wsgi_app
        original_debug = app.debug

        def restore_app_state():
            app.config.clear()
            app.config.update(original_config)
            app.debug = original_debug
            app.wsgi_app = original_wsgi_app

        self.addCleanup(restore_app_state)

        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        self.db_path = str(Path(temp_dir.name) / "test_prod_config.db")

        app.config["DATABASE"] = self.db_path
        app.config["TESTING"] = True
        with app.app_context():
            init_db()

    def configure_with_env(self, env_updates, remove_keys=()):
        patched_env = dict(os.environ)
        for key in remove_keys:
            patched_env.pop(key, None)
        patched_env.update(env_updates)

        with patch.dict(os.environ, patched_env, clear=True):
            configure_app(app)
            app.config["DATABASE"] = self.db_path
            app.config["TESTING"] = True

    def test_production_mode_enables_secure_cookies_and_disables_debug(self):
        self.configure_with_env(
            {
                "FLASK_ENV": "production",
                "SECRET_KEY": PRODUCTION_TEST_SECRET,
            },
            remove_keys=("APP_ENV",),
        )

        self.assertFalse(app.config["DEBUG"])
        self.assertFalse(app.debug)
        self.assertTrue(app.config["SESSION_COOKIE_SECURE"])
        self.assertTrue(app.config["SESSION_COOKIE_HTTPONLY"])
        self.assertEqual(app.config["SESSION_COOKIE_SAMESITE"], "Lax")
        self.assertIsInstance(app.wsgi_app, ProxyFix)

        with self.assertRaises(RuntimeError):
            self.configure_with_env(
                {
                    "FLASK_ENV": "production",
                    "SECRET_KEY": "too-short-secret",
                },
                remove_keys=("APP_ENV",),
            )

        with self.assertRaises(KeyError):
            self.configure_with_env(
                {"FLASK_ENV": "production"},
                remove_keys=("APP_ENV", "SECRET_KEY"),
            )

    def test_development_mode_allows_http_cookies(self):
        self.configure_with_env(
            {"SECRET_KEY": DEV_TEST_SECRET},
            remove_keys=("FLASK_ENV", "APP_ENV"),
        )
        self.assertTrue(app.config["DEBUG"])
        self.assertFalse(app.config["SESSION_COOKIE_SECURE"])
        self.assertTrue(app.config["SESSION_COOKIE_HTTPONLY"])
        self.assertEqual(app.config["SESSION_COOKIE_SAMESITE"], "Lax")

        self.configure_with_env(
            {
                "FLASK_ENV": "development",
                "SECRET_KEY": DEV_TEST_SECRET,
            },
            remove_keys=("APP_ENV",),
        )
        self.assertFalse(app.config["SESSION_COOKIE_SECURE"])
        self.assertNotIsInstance(app.wsgi_app, ProxyFix)

        client = app.test_client()
        response = client.get("/login")
        self.assertEqual(response.status_code, 200)
        set_cookie_headers = response.headers.getlist("Set-Cookie")
        self.assertTrue(
            all("Secure" not in header for header in set_cookie_headers)
        )

    def test_hsts_header_enabled_over_https_or_production(self):
        self.configure_with_env(
            {
                "FLASK_ENV": "development",
                "SECRET_KEY": DEV_TEST_SECRET,
            },
            remove_keys=("APP_ENV",),
        )
        dev_client = app.test_client()

        http_response = dev_client.get("/privacy")
        self.assertEqual(http_response.status_code, 200)
        self.assertNotIn(
            "Strict-Transport-Security",
            http_response.headers,
        )

        https_response = dev_client.get(
            "/privacy",
            base_url="https://localhost",
        )
        self.assertEqual(https_response.status_code, 200)
        self.assertEqual(
            https_response.headers["Strict-Transport-Security"],
            HSTS_PRODUCTION_HEADER,
        )

        self.configure_with_env(
            {
                "FLASK_ENV": "production",
                "SECRET_KEY": PRODUCTION_TEST_SECRET,
            },
            remove_keys=("APP_ENV",),
        )
        prod_client = app.test_client()
        forwarded_response = prod_client.get(
            "/privacy",
            headers={"X-Forwarded-Proto": "https"},
        )
        self.assertEqual(forwarded_response.status_code, 200)
        self.assertEqual(
            forwarded_response.headers["Strict-Transport-Security"],
            HSTS_PRODUCTION_HEADER,
        )

    def test_proxy_fix_recognizes_https_forwarded_proto(self):
        self.configure_with_env(
            {
                "FLASK_ENV": "production",
                "SECRET_KEY": PRODUCTION_TEST_SECRET,
            },
            remove_keys=("APP_ENV",),
        )

        with app.test_client() as prod_client:
            plain_response = prod_client.get("/privacy")
            self.assertEqual(plain_response.status_code, 200)
            self.assertFalse(request.is_secure)

            proxied_response = prod_client.get(
                "/privacy",
                headers={
                    "X-Forwarded-Proto": "https",
                    "X-Forwarded-For": "203.0.113.42",
                },
            )
            self.assertEqual(proxied_response.status_code, 200)
            self.assertTrue(request.is_secure)
            self.assertEqual(request.scheme, "https")
            self.assertEqual(request.remote_addr, "203.0.113.42")


if __name__ == "__main__":
    unittest.main()
