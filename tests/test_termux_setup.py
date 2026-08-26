import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class TermuxSetupTests(unittest.TestCase):
    def test_termux_uses_bot_only_dependencies(self):
        requirements = (ROOT / "requirements-termux.txt").read_text()
        setup_script = (ROOT / "termux" / "setup_signal_bot.sh").read_text()
        runner_script = (ROOT / "termux" / "signal_bot.sh").read_text()

        self.assertIn("python-telegram-bot", requirements)
        self.assertIn("python-dotenv", requirements)
        self.assertNotIn("fastapi", requirements.lower())
        self.assertNotIn("uvicorn", requirements.lower())
        self.assertIn("requirements-termux.txt", setup_script)
        self.assertIn("signal_bot.py", runner_script)
        self.assertNotIn("signal_service.py", runner_script)


if __name__ == "__main__":
    unittest.main()
