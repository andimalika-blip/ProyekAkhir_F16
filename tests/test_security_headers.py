
import unittest

from flask import Flask
from security_headers import apply_security_headers


class SecurityHeadersTests(unittest.TestCase):

    def setUp(self):
        self.app = Flask(__name__)
        self.app.config["TESTING"] = True
        self.app.config["SECURITY_HSTS_ENABLED"] = False

        self.app.after_request(apply_security_headers)

        @self.app.route("/")
        def index():
            return "Sahabat Lansia"

        self.client = self.app.test_client()

    def test_content_security_policy(self):
        response = self.client.get("/")
        policy = response.headers["Content-Security-Policy"]

        self.assertIn("default-src 'self'", policy)
        self.assertIn("script-src 'self'", policy)
        self.assertIn("object-src 'none'", policy)
        self.assertIn("frame-ancestors 'none'", policy)
        self.assertNotIn("'unsafe-inline'", policy)
        self.assertNotIn("'unsafe-eval'", policy)

    def test_clickjacking_protection(self):
        response = self.client.get("/")
        self.assertEqual(
            response.headers["X-Frame-Options"],
            "DENY"
        )

    def test_content_type_protection(self):
        response = self.client.get("/")
        self.assertEqual(
            response.headers["X-Content-Type-Options"],
            "nosniff"
        )

    def test_referrer_policy(self):
        response = self.client.get("/")
        self.assertEqual(
            response.headers["Referrer-Policy"],
            "no-referrer"
        )

    def test_permissions_policy(self):
        response = self.client.get("/")
        policy = response.headers["Permissions-Policy"]

        self.assertIn("camera=()", policy)
        self.assertIn("microphone=()", policy)
        self.assertIn("geolocation=()", policy)

    def test_hsts_disabled(self):
        response = self.client.get("/")
        self.assertNotIn(
            "Strict-Transport-Security",
            response.headers
        )

    def test_hsts_enabled(self):
        self.app.config["SECURITY_HSTS_ENABLED"] = True
        response = self.client.get(
            "/", base_url="https://localhost"
        )

        self.assertEqual(
            response.headers["Strict-Transport-Security"],
            "max-age=86400"
        )

    def test_sensitive_page_cache(self):
        response = self.client.get("/")
        self.assertEqual(
            response.headers["Cache-Control"],
            "no-store"
        )

    def test_error_response_headers(self):
        response = self.client.get("/nonexistent")

        self.assertEqual(response.status_code, 404)
        self.assertIn(
            "Content-Security-Policy",
            response.headers
        )


if __name__ == "__main__":
    unittest.main()