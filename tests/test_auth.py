import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException

import auth
import database


class AuthTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        database.DB_PATH = Path(self.tempdir.name) / "test.db"
        database.init_db()
        self.secret = "s" * 48

    def tearDown(self):
        self.tempdir.cleanup()

    def test_code_creates_bearer_session_and_logout_revokes_it(self):
        with patch.dict(os.environ, {"AUTH_SECRET": self.secret}):
            database.save_auth_code(123, auth.hash_code(123, "123456"), "2999-01-01T00:00:00+00:00")
            token, _ = auth.verify_login_code(123, "123456")
            self.assertEqual(auth.authenticated_user(f"Bearer {token}"), 123)

            auth.logout_session(f"Bearer {token}")
            with self.assertRaises(HTTPException):
                auth.authenticated_user(f"Bearer {token}")

    def test_wrong_code_is_rejected(self):
        with patch.dict(os.environ, {"AUTH_SECRET": self.secret}):
            database.save_auth_code(123, auth.hash_code(123, "123456"), "2999-01-01T00:00:00+00:00")
            with self.assertRaisesRegex(ValueError, "Invalid"):
                auth.verify_login_code(123, "654321")


if __name__ == "__main__":
    unittest.main()
