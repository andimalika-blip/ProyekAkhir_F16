"""Admin route authorization, validation and persistent catalog tests."""
import re
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from app import app
from database import get_db, init_db
from news import seed_sample_articles


class news_admin_tests(TestCase):
    def setUp(self):
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        config = patch.dict(app.config, TESTING=True,
                            DATABASE=str(Path(temp_dir.name) / "test.db"),
                            SECRET_KEY="admin-test-only", WTF_CSRF_ENABLED=True,
                            AUTH_RATE_LIMIT_ENABLED=False)
        config.start()
        self.addCleanup(config.stop)
        with app.app_context():
            init_db()
            db = get_db()
            for role in ("user", "admin"):
                db.execute("INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                           (role, "unused-test-hash", role))
            db.commit()
        self.client = app.test_client()
        self.form = dict(title="Admin example", category="scam", summary="Example summary",
                         content="Example body", prevention_tips="Check the source.",
                         source_name="Example", source_url="https://example.com/",
                         published_at="2026-01-01")

    def sign_in(self, user_id=2):
        with self.client.session_transaction() as session:
            session["user_id"] = user_id

    def token(self, path="/news/admin/add"):
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200)
        match = re.search(r'name="csrf_token"\s+value="([^"]+)"', response.get_data(as_text=True))
        self.assertIsNotNone(match)
        return match.group(1)

    def rows(self):
        with app.app_context():
            return [dict(row) for row in get_db().execute("SELECT * FROM articles ORDER BY id")]

    def seed(self):
        with app.app_context():
            seed_sample_articles()

    def test_anonymous_admin_redirect(self):
        self.assertEqual(self.client.get("/news/admin").status_code, 302)

    def test_regular_user_cannot_access_admin(self):
        self.sign_in(1)
        token = self.token("/news/")
        before = self.rows()
        for path in ("/news/admin", "/news/admin/add", "/news/admin/edit/1"):
            self.assertEqual(self.client.get(path).status_code, 403)
        for path in ("/news/admin/add", "/news/admin/edit/1", "/news/admin/delete/1"):
            self.assertEqual(self.client.post(path, data=dict(self.form, csrf_token=token)).status_code, 403)
        self.assertEqual(self.rows(), before)

    def test_admin_create_persists(self):
        self.sign_in()
        token = self.token()
        self.assertEqual(self.client.post("/news/admin/add", data=dict(self.form, csrf_token=token)).status_code, 302)
        self.seed()
        self.assertEqual(len(self.rows()), 7)
        self.assertIn(self.form["title"], [row["title"] for row in self.rows()])

    def test_admin_edit_persists(self):
        self.sign_in()
        token = self.token("/news/admin/edit/1")
        self.assertEqual(self.client.post("/news/admin/edit/1", data=dict(self.form, csrf_token=token)).status_code, 302)
        self.seed()
        row = self.rows()[0]
        self.assertEqual(row["id"], 1)
        self.assertEqual(row["title"], self.form["title"])
        self.assertEqual(row["summary"], self.form["summary"])
        self.assertEqual(len(self.rows()), 6)

    def test_admin_delete_persists(self):
        self.sign_in()
        token = self.token()
        self.assertEqual(self.client.post("/news/admin/delete/1", data={"csrf_token": token}).status_code, 302)
        self.seed()
        self.assertEqual(len(self.rows()), 5)
        self.assertNotIn(1, [row["id"] for row in self.rows()])

    def test_delete_all_stays_empty(self):
        self.sign_in()
        token = self.token()
        for row in self.rows():
            self.assertEqual(self.client.post(f'/news/admin/delete/{row["id"]}', data={"csrf_token": token}).status_code, 302)
        self.seed()
        self.assertEqual(self.rows(), [])

    def test_admin_mutations_require_csrf(self):
        self.sign_in()
        self.token()
        before = self.rows()
        for path in ("/news/admin/add", "/news/admin/edit/1", "/news/admin/delete/1"):
            self.assertEqual(self.client.post(path, data=self.form).status_code, 400)
        self.assertEqual(self.client.get("/news/admin/delete/1").status_code, 405)
        self.assertEqual(self.rows(), before)

    def test_invalid_article_rejected(self):
        self.sign_in()
        token = self.token()
        before = self.rows()
        response = self.client.post("/news/admin/add", data=dict(self.form, source_url="javascript:alert(1)", csrf_token=token))
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.rows(), before)

    def test_legacy_empty_catalog_stays_empty(self):
        self.seed()
        with app.app_context():
            db = get_db()
            db.execute("DELETE FROM articles")
            db.execute("DROP TABLE news_metadata")
            db.commit()
        self.seed()
        self.assertEqual(self.rows(), [])
