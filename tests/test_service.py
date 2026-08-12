import os
import sys
import unittest
from unittest.mock import patch

import service


class ServiceTests(unittest.TestCase):
    def test_commands_start_bot_and_api_on_railway_port(self):
        with patch.dict(os.environ, {"PORT": "9123"}):
            commands = service.command_set()

        self.assertEqual(commands[0], [sys.executable, "bot.py"])
        self.assertIn("uvicorn", commands[1])
        self.assertIn("9123", commands[1])
        self.assertIn("api:app", commands[1])


if __name__ == "__main__":
    unittest.main()
