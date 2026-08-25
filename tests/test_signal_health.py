import unittest

import signal_health


class SignalHealthTests(unittest.TestCase):
    def test_health(self):
        self.assertEqual(
            signal_health.health(), {"status": "ok", "service": "signal-bot"}
        )


if __name__ == "__main__":
    unittest.main()
