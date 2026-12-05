"""Exercise the tutorial catalog and its integration with the shared Flask app."""

import secrets
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from markupsafe import escape
from werkzeug.security import generate_password_hash

import auth
from app import app
from database import get_db, init_db
from learning import load_tutorials


class learning_tests(TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        config = patch.dict(
            app.config,
            TESTING=True,
            SECRET_KEY=secrets.token_hex(32),
            DATABASE=str(Path(self.temp_dir.name) / "test.db"),
        )
        config.start()
        self.addCleanup(config.stop)

        with app.app_context():
            init_db()

        self.client = app.test_client()

    def sign_in(self):
        with app.app_context():
            db = get_db()
            cursor = db.execute(
                "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                ("test_reader", generate_password_hash("Demo1234"), "user"),
            )
            user_id = cursor.lastrowid
            db.commit()

        with self.client.session_transaction() as user_session:
            user_session.update(user_id=user_id, username="test_reader", role="user")

    def test_catalog_has_four_apps_and_twelve_unique_tutorials(self):
        catalog = load_tutorials()
        self.assertEqual(len(catalog), 4)
        self.assertEqual({item["id"] for item in catalog}, {
            "whatsapp", "youtube", "google_maps", "google_chrome",
        })

        tutorial_ids = set()
        for item in catalog:
            self.assertTrue(item["name"])
            self.assertTrue(item["description"])
            self.assertEqual(len(item["tutorials"]), 3)
            for tutorial in item["tutorials"]:
                self.assertRegex(tutorial["id"], r"^[a-z0-9]+(?:_[a-z0-9]+)*$")
                self.assertNotIn(tutorial["id"], tutorial_ids)
                tutorial_ids.add(tutorial["id"])
                self.assertTrue(tutorial["title"])
                self.assertLessEqual(3, len(tutorial["steps"]))
                self.assertLessEqual(len(tutorial["steps"]), 6)
                for step in tutorial["steps"]:
                    self.assertTrue(step["text"].strip())
                    self.assertIsInstance(step["image"], str)

    def test_every_learning_page_requires_the_shared_sign_in(self):
        first_tutorial = load_tutorials()[0]["tutorials"][0]["id"]
        for path in ("/learning/", "/learning/app/whatsapp", f"/learning/tutorial/{first_tutorial}"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 302)
                self.assertEqual(response.location, "/login")

    def test_tutorials_stay_closed_until_shared_sign_in_is_available(self):
        self.sign_in()
        with patch.object(auth, "login_required", None, create=True):
            response = self.client.get("/learning/")
        self.assertEqual(response.status_code, 503)
        self.assertIn(b"when sign-in is ready", response.data)

    def test_overview_links_to_all_apps_and_tutorial_pages(self):
        self.sign_in()
        overview = self.client.get("/learning/")
        self.assertEqual(overview.status_code, 200)
        for item in load_tutorials():
            app_path = f"/learning/app/{item['id']}"
            self.assertIn(f'href="{app_path}"'.encode(), overview.data)
            app_page = self.client.get(app_path)
            self.assertEqual(app_page.status_code, 200)
            for tutorial in item["tutorials"]:
                path = f"/learning/tutorial/{tutorial['id']}"
                with self.subTest(path=path):
                    self.assertIn(f'href="{path}"'.encode(), app_page.data)
                    page = self.client.get(path)
                    self.assertEqual(page.status_code, 200)
                    self.assertIn(escape(tutorial["title"]).encode(), page.data)
                    self.assertIn(f'href="{app_path}"'.encode(), page.data)
                    for step in tutorial["steps"]:
                        self.assertIn(escape(step["text"]).encode(), page.data)

    def test_first_and_last_tutorials_only_link_in_the_available_direction(self):
        self.sign_in()
        tutorials = load_tutorials()[0]["tutorials"]
        first_page = self.client.get(f"/learning/tutorial/{tutorials[0]['id']}")
        last_page = self.client.get(f"/learning/tutorial/{tutorials[-1]['id']}")
        self.assertNotIn(b'rel="prev"', first_page.data)
        self.assertIn(b'rel="next"', first_page.data)
        self.assertIn(b'rel="prev"', last_page.data)
        self.assertNotIn(b'rel="next"', last_page.data)

    def test_unknown_app_and_tutorial_return_not_found(self):
        self.sign_in()
        self.assertEqual(self.client.get("/learning/app/unknown").status_code, 404)
        self.assertEqual(self.client.get("/learning/tutorial/unknown").status_code, 404)
