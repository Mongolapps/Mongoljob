import os
import sys
import unittest
from unittest.mock import patch

import signal_service


class SignalServiceTests(unittest.TestCase):
    def test_commands_start_signal_bot_and_health_server(self):
        with patch.dict(os.environ, {"PORT": "9124"}):
            commands = signal_service.command_set()

        self.assertEqual(commands[0], [sys.executable, "signal_bot.py"])
        self.assertIn("uvicorn", commands[1])
        self.assertIn("signal_health:app", commands[1])
        self.assertIn("9124", commands[1])


if __name__ == "__main__":
    unittest.main()
