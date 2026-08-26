import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import signal_database as db


class SignalDatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_path = db.DB_PATH
        db.DB_PATH = str(Path(self.temp_dir.name) / "signal.db")
        db.init_db()

    def tearDown(self):
        db.DB_PATH = self.original_path
        self.temp_dir.cleanup()

    def create_signal(self, number: int = 1) -> int:
        opened = datetime(2026, 8, 25, 15, number, tzinfo=timezone.utc)
        return db.create_signal(
            signal_date="2026-08-25",
            asset="EUR/USD",
            timeframe_minutes=1,
            direction="BUY",
            opened_at=opened.isoformat(),
            closes_at=(opened + timedelta(minutes=1)).isoformat(),
            created_by=99,
            daily_limit=3,
        )

    def test_vip_request_can_be_approved_once(self):
        db.submit_vip_request(
            123,
            "member",
            "Member Name",
            "EO-42",
            "proof-file",
            "photo",
        )

        row = db.get_vip_user(123)
        self.assertEqual(row["status"], "pending")
        self.assertEqual(row["expert_account_id"], "EO-42")
        self.assertTrue(db.set_vip_status(123, "approved", 99))
        self.assertFalse(db.set_vip_status(123, "approved", 99))
        self.assertEqual(db.vip_counts()["approved"], 1)

    def test_environment_path_is_read_when_connection_opens(self):
        environment_path = Path(self.temp_dir.name) / "from-env.db"
        db.DB_PATH = None

        with patch.dict(
            os.environ,
            {"SIGNAL_DATABASE_PATH": str(environment_path)},
        ):
            db.init_db()

        self.assertTrue(environment_path.exists())

    def test_three_signal_daily_limit_is_atomic(self):
        ids = [self.create_signal(number) for number in range(1, 4)]
        self.assertEqual(len(ids), 3)
        self.assertEqual(db.count_signals_for_date("2026-08-25"), 3)

        with self.assertRaises(db.DailySignalLimitReached):
            self.create_signal(4)

    def test_failed_unpublished_signal_frees_daily_slot(self):
        ids = [self.create_signal(number) for number in range(1, 4)]
        self.assertTrue(db.cancel_signal(ids[-1]))
        replacement = self.create_signal(4)

        row = db.get_signal(replacement)
        self.assertEqual(row["sequence_no"], 3)
        self.assertEqual(db.count_signals_for_date("2026-08-25"), 3)

    def test_result_requires_pending_signal_and_updates_accuracy(self):
        first = self.create_signal(1)
        second = self.create_signal(2)
        db.set_signal_message(first, 501)
        db.set_signal_message(second, 502)
        db.resolve_signal(first, "win", "proof-1", "photo", 601)
        db.resolve_signal(second, "lose", "proof-2", "photo", 602)

        stats = db.stats_for_date("2026-08-25")
        self.assertEqual(stats["win"], 1)
        self.assertEqual(stats["lose"], 1)
        self.assertEqual(stats["accuracy"], 50)
        with self.assertRaises(db.SignalAlreadyResolved):
            db.resolve_signal(first, "win", "again", "photo", 603)


if __name__ == "__main__":
    unittest.main()
