import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from app import app
from database import init_db, get_db


class rate_limit_tests(TestCase):
    def setUp(self):
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        config = patch.dict(app.config, TESTING=True,
                            DATABASE=str(Path(temp_dir.name) / 'test.db'),
                            SECRET_KEY='rate-limit-testing-only',
                            WTF_CSRF_ENABLED=False,
                            AUTH_RATE_LIMIT_ENABLED=True,
                            TRUST_PYTHONANYWHERE_PROXY=False)
        config.start()
        self.addCleanup(config.stop)
        clock = patch('rate_limit.time', return_value=10000)
        self.clock = clock.start()
        self.addCleanup(clock.stop)
        with app.app_context():
            init_db()
        self.client = app.test_client()

    def post(self, path='/login', ip='192.0.2.1', **kwargs):
        return self.client.post(path, environ_overrides={'REMOTE_ADDR': ip}, **kwargs)

    def test_login_minute_limit(self):
        for _ in range(5):
            self.assertEqual(self.post().status_code, 200)
        response = self.post()
        self.assertEqual(response.status_code, 429)
        self.assertEqual(response.headers['Retry-After'], '60')

    def test_login_hour_limit(self):
        for i in range(6):
            self.clock.return_value = 10000 + i * 60
            for _ in range(5):
                self.assertEqual(self.post().status_code, 200)
        self.clock.return_value += 60
        self.assertEqual(self.post().status_code, 429)

    def test_registration_limit(self):
        for _ in range(5):
            self.assertEqual(self.post('/register').status_code, 200)
        self.assertEqual(self.post('/register').status_code, 429)
        self.assertEqual(self.post().status_code, 200)

    def test_window_expires(self):
        for _ in range(5):
            self.post()
        self.assertEqual(self.post().status_code, 429)
        self.clock.return_value += 60
        self.assertEqual(self.post().status_code, 200)

    def test_get_and_other_ip_unaffected(self):
        for _ in range(5):
            self.post()
        self.assertEqual(self.client.get('/login').status_code, 200)
        self.assertEqual(self.post(ip='192.0.2.2').status_code, 200)

    def test_persistence_and_untrusted_header(self):
        for _ in range(5):
            self.post()
        self.client = app.test_client()
        self.assertEqual(self.post(headers={'X-Real-IP': '192.0.2.2'}).status_code, 429)
        with app.app_context():
            rows = get_db().execute('SELECT client_key FROM auth_attempts').fetchall()
            self.assertEqual(len(rows), 5)
            self.assertTrue(all(len(row[0]) == 64 for row in rows))

    def test_trusted_proxy(self):
        with patch.dict(app.config, TRUST_PYTHONANYWHERE_PROXY=True):
            for _ in range(5):
                self.post(headers={'X-Real-IP': '192.0.2.2'})
            self.assertEqual(self.post(headers={'X-Real-IP': '192.0.2.2'}).status_code, 429)
            self.assertEqual(self.post(headers={'X-Real-IP': '192.0.2.3'}).status_code, 200)

    def test_csrf_still_required(self):
        with patch.dict(app.config, WTF_CSRF_ENABLED=True):
            self.assertEqual(self.post().status_code, 400)
