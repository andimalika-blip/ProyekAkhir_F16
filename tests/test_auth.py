
import os
import re
import unittest
import tempfile

from unittest.mock import patch

from flask import g
from werkzeug.exceptions import Forbidden
from werkzeug.security import check_password_hash

from app import app
from database import get_db, init_db
from auth import admin_required


class test_auth(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        database_path = os.path.join(
            self.temp_dir.name,
            "test.db"
        )

        config_patch = patch.dict(
            app.config,
            {
                "TESTING": True,
                "DATABASE": database_path,
                "SECRET_KEY": "automated-testing-only",
                "WTF_CSRF_ENABLED": True
            }
        )

        config_patch.start()
        self.addCleanup(config_patch.stop)

        with app.app_context():
            init_db()

        self.client = app.test_client()

    def get_csrf_token(self, path):
        response = self.client.get(path)

        html = response.get_data(as_text=True)

        token = re.search(
            r'name="csrf_token"\s+value="([^"]+)"',
            html
        )

        self.assertIsNotNone(token)

        return token.group(1)

    def register_user(
        self,
        username="test_user",
        password="Demo1234",
        confirm_password="Demo1234"
    ):
        csrf_token = self.get_csrf_token("/register")

        return self.client.post(
            "/register",
            data={
                "username": username,
                "password": password,
                "confirm_password": confirm_password,
                "csrf_token": csrf_token
            },
            follow_redirects=True
        )

    def login_user(
        self,
        username="test_user",
        password="Demo1234"
    ):
        csrf_token = self.get_csrf_token("/login")

        return self.client.post(
            "/login",
            data={
                "username": username,
                "password": password,
                "csrf_token": csrf_token
            },
            follow_redirects=True
        )

    def test_registration_success(self):
        response = self.register_user()

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            b"Account created successfully",
            response.data
        )

        with app.app_context():
            user = get_db().execute(
                "SELECT * FROM users WHERE username = ?",
                ("test_user",)
            ).fetchone()

            self.assertIsNotNone(user)
            self.assertEqual(user["role"], "user")

            self.assertNotEqual(
                user["password_hash"],
                "Demo1234"
            )

            self.assertTrue(
                check_password_hash(
                    user["password_hash"],
                    "Demo1234"
                )
            )

    def test_duplicate_username(self):
        self.register_user()

        response = self.register_user()

        self.assertIn(
            b"Username is already taken",
            response.data
        )

        with app.app_context():
            count = get_db().execute(
                "SELECT COUNT(*) FROM users"
            ).fetchone()[0]

            self.assertEqual(count, 1)

    def test_short_password(self):
        response = self.register_user(
            password="123",
            confirm_password="123"
        )

        self.assertIn(
            b"Password must be at least 8 characters",
            response.data
        )

    def test_password_mismatch(self):
        response = self.register_user(
            confirm_password="Different123"
        )

        self.assertIn(
            b"Passwords do not match",
            response.data
        )

    def test_empty_username(self):
        response = self.register_user(username="")

        self.assertIn(
            b"Username is required",
            response.data
        )

    def test_login_success(self):
        self.register_user()

        response = self.login_user()

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            b"Welcome, test_user!",
            response.data
        )

        with self.client.session_transaction() as session:
            self.assertIsNotNone(session.get("user_id"))
            self.assertEqual(session["username"], "test_user")
            self.assertEqual(session["role"], "user")

    def test_invalid_password(self):
        self.register_user()

        response = self.login_user(
            password="Wrong1234"
        )

        self.assertIn(
            b"Invalid username or password",
            response.data
        )

        with self.client.session_transaction() as session:
            self.assertIsNone(session.get("user_id"))

    def test_unknown_username(self):
        response = self.login_user(
            username="unknown_user"
        )

        self.assertIn(
            b"Invalid username or password",
            response.data
        )

    def test_protected_routes(self):
        paths = ["/", "/learning/", "/news/"]

        for path in paths:
            with self.subTest(path=path):
                response = self.client.get(path)

                self.assertEqual(response.status_code, 302)

                self.assertTrue(
                    response.headers["Location"].endswith(
                        "/login"
                    )
                )

    def test_session_persistence(self):
        self.register_user()
        self.login_user()

        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            b"Welcome, test_user!",
            response.data
        )

    def test_logout(self):
        self.register_user()
        self.login_user()

        csrf_token = self.get_csrf_token("/")

        response = self.client.post(
            "/logout",
            data={"csrf_token": csrf_token},
            follow_redirects=True
        )

        self.assertIn(
            b"You have logged out successfully",
            response.data
        )

        with self.client.session_transaction() as session:
            self.assertIsNone(session.get("user_id"))

        response = self.client.get("/")

        self.assertEqual(response.status_code, 302)

    def test_logout_get_rejected(self):
        response = self.client.get("/logout")

        self.assertEqual(response.status_code, 405)

    def test_csrf_protection(self):
        response = self.client.post("/logout")

        self.assertEqual(response.status_code, 400)

    def test_deleted_user_session(self):
        self.register_user()
        self.login_user()

        with app.app_context():
            db = get_db()

            db.execute(
                "DELETE FROM users WHERE username = ?",
                ("test_user",)
            )

            db.commit()

        response = self.client.get("/")

        self.assertEqual(response.status_code, 302)

        with self.client.session_transaction() as session:
            self.assertIsNone(session.get("user_id"))

    def test_admin_rejects_normal_user(self):
        with app.test_request_context():
            g.user = {"role": "user"}

            protected_view = admin_required(
                lambda: "Allowed"
            )

            with self.assertRaises(Forbidden):
                protected_view()

    def test_admin_allows_admin(self):
        with app.test_request_context():
            g.user = {"role": "admin"}

            protected_view = admin_required(
                lambda: "Allowed"
            )

            self.assertEqual(
                protected_view(),
                "Allowed"
            )


if __name__ == "__main__":
    unittest.main()
