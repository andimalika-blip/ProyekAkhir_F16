
import os
import unittest

os.environ.setdefault(
    "SECRET_KEY",
    "temporary-privacy-test-secret-key"
)

from app import app


class PrivacyTests(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()

    def test_privacy_is_public(self):
        response = self.client.get("/privacy")

        self.assertEqual(response.status_code, 200)

    def test_privacy_notice_content(self):
        response = self.client.get("/privacy")

        self.assertIn(b"Privacy Notice", response.data)
        self.assertIn(b"Information We Collect", response.data)
        self.assertIn(b"Data Security", response.data)
        self.assertIn(b"Data Retention", response.data)

    def test_register_contains_privacy_link(self):
        response = self.client.get("/register")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'href="/privacy"', response.data)

    def test_login_contains_privacy_link(self):
        response = self.client.get("/login")

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'href="/privacy"', response.data)

    def test_privacy_security_headers(self):
        response = self.client.get("/privacy")

        self.assertIn(
            "Content-Security-Policy",
            response.headers
        )

        self.assertEqual(
            response.headers["X-Frame-Options"],
            "DENY"
        )

        self.assertEqual(
            response.headers["Cache-Control"],
            "no-store"
        )


if __name__ == "__main__":
    unittest.main()
