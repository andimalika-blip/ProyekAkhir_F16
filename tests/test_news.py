"""Integration tests for the curated News & Safety Center."""
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from markupsafe import escape
from werkzeug.security import generate_password_hash

from app import app
from database import get_db, init_db
from news import init_articles_table, seed_sample_articles, sample_articles


class news_tests(TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        config = patch.dict(app.config, {
            "TESTING": True,
            "DATABASE": str(Path(self.temp_dir.name) / "test.db"),
            "SECRET_KEY": "news-testing-only",
            "WTF_CSRF_ENABLED": True,
        })
        config.start()
        self.addCleanup(config.stop)
        with app.app_context():
            init_db()
            init_articles_table()
            db = get_db()
            cursor = db.execute(
                "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                ("news_reader", generate_password_hash("Demo1234"), "user"),
            )
            self.user_id = cursor.lastrowid
            db.commit()
        self.client = app.test_client()

    def sign_in(self):
        with self.client.session_transaction() as user_session:
            user_session.update(user_id=self.user_id, username="news_reader", role="user")

    def get_articles(self):
        with app.app_context():
            return get_db().execute("SELECT * FROM articles ORDER BY id").fetchall()

    def seed_articles(self):
        with app.app_context():
            seed_sample_articles()

    def assert_article_visible(self, response, article):
        self.assertIn(str(escape(article["title"])).encode("utf-8"), response.data)

    def test_fresh_database(self):
        self.assertEqual(len(self.get_articles()), 0)
        self.seed_articles()
        rows = self.get_articles()
        self.assertEqual(len(rows), 6)
        self.assertEqual({row["title"] for row in rows}, {a["title"] for a in sample_articles})

    def test_duplicate_prevention(self):
        self.seed_articles()
        before = [dict(row) for row in self.get_articles()]
        self.seed_articles()
        self.assertEqual([dict(row) for row in self.get_articles()], before)

    def test_incomplete_database(self):
        self.seed_articles()
        with app.app_context():
            db = get_db()
            db.execute("DELETE FROM articles WHERE title = ?", (sample_articles[-1]["title"],))
            db.commit()
        self.assertEqual(len(self.get_articles()), 5)
        self.seed_articles()
        self.assertEqual(len(self.get_articles()), 6)
        with app.app_context():
            self.assertIsNotNone(get_db().execute("SELECT id FROM users WHERE id = ?", (self.user_id,)).fetchone())

    def test_existing_article_update(self):
        self.seed_articles()
        original = self.get_articles()[0]
        with app.app_context():
            db = get_db()
            db.execute("UPDATE articles SET summary = ? WHERE id = ?", ("Outdated summary", original["id"]))
            db.commit()
        self.seed_articles()
        updated = self.get_articles()[0]
        self.assertEqual(updated["id"], original["id"])
        self.assertEqual(updated["summary"], original["summary"])

    def test_legacy_title_migration(self):
        self.seed_articles()
        new_title = "The Risks of Online Gambling for Your Family"
        old_title = "Beware of Fake Websites Impersonating OJK Anti-Scam Services"
        with app.app_context():
            db = get_db()
            row = db.execute("SELECT id FROM articles WHERE title = ?", (new_title,)).fetchone()
            self.assertIsNotNone(row)
            article_id = row["id"]
            db.execute("UPDATE articles SET title = ? WHERE id = ?", (old_title, article_id))
            db.commit()
        self.seed_articles()
        rows = self.get_articles()
        self.assertEqual(len(rows), 6)
        self.assertNotIn(old_title, {row["title"] for row in rows})
        self.assertEqual(next(row["id"] for row in rows if row["title"] == new_title), article_id)

    def test_news_requires_login(self):
        for path in ("/news/", "/news/1", "/news/?category=scam"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response.headers["Location"].endswith("/login"))

    def test_news_index(self):
        self.sign_in()
        response = self.client.get("/news/")
        self.assertEqual(response.status_code, 200)
        for article in sample_articles:
            self.assert_article_visible(response, article)

    def test_category_filters(self):
        self.sign_in()
        for category, count in {"scam": 3, "judol": 2, "keamanan": 1}.items():
            with self.subTest(category=category):
                response = self.client.get("/news/", query_string={"category": category})
                self.assertEqual(response.status_code, 200)
                expected = [a for a in sample_articles if a["category"] == category]
                self.assertEqual(len(expected), count)
                for article in sample_articles:
                    title = str(escape(article["title"])).encode("utf-8")
                    if article["category"] == category:
                        self.assertIn(title, response.data)
                    else:
                        self.assertNotIn(title, response.data)

    def test_invalid_category(self):
        self.sign_in()
        response = self.client.get("/news/?category=unknown")
        self.assertEqual(response.status_code, 200)
        for article in sample_articles:
            self.assert_article_visible(response, article)

    def test_article_details(self):
        self.sign_in()
        self.seed_articles()
        for article in self.get_articles():
            with self.subTest(article_id=article["id"]):
                response = self.client.get(f'/news/{article["id"]}')
                self.assertEqual(response.status_code, 200)
                self.assert_article_visible(response, article)
                self.assertIn(str(escape(article["source_url"])).encode("utf-8"), response.data)
                self.assertIn(b"How to Protect Yourself", response.data)

    def test_missing_article(self):
        self.sign_in()
        response = self.client.get("/news/999999")
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers["Location"].endswith("/news/"))
        response = self.client.get(response.headers["Location"])
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Article not found.", response.data)

    def test_news_locked_after_logout(self):
        self.sign_in()
        response = self.client.get("/news/")
        self.assertEqual(response.status_code, 200)
        # Obtain the signed token from the rendered logout form.
        import re
        token = re.search(r'name="csrf_token"\s+value="([^"]+)"', response.get_data(as_text=True))
        self.assertIsNotNone(token)
        response = self.client.post("/logout", data={"csrf_token": token.group(1)})
        self.assertEqual(response.status_code, 302)
        for path in ("/news/", "/news/1"):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 302)
            self.assertTrue(response.headers["Location"].endswith("/login"))
