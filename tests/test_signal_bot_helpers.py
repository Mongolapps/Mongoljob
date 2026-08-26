import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import signal_bot
from telegram import InlineKeyboardMarkup, ReplyKeyboardRemove


class SignalBotHelperTests(unittest.TestCase):
    def test_admin_id_parser_ignores_invalid_values(self):
        self.assertEqual(signal_bot.parse_admin_ids("123, bad, 0, 456"), {123, 456})

    def test_setup_post_has_asset_before_direction(self):
        text = signal_bot.setup_post_text("EUR/USD", 3)
        self.assertIn("ДАРААГИЙН АРИЛЖАА", text)
        self.assertIn("EUR/USD", text)
        self.assertIn("3 минут", text)
        self.assertNotIn("BUY", text)
        self.assertNotIn("SELL", text)

    def test_signal_and_result_text_include_daily_sequence(self):
        row = {
            "sequence_no": 2,
            "asset": "EUR/USD",
            "timeframe_minutes": 1,
            "direction": "BUY",
            "opened_at": "2026-08-25T23:25:00+08:00",
            "closes_at": "2026-08-25T23:26:00+08:00",
        }
        signal_text = signal_bot.signal_post_text(row)
        result_text = signal_bot.result_caption(
            row, "win", {"win": 2, "lose": 0, "accuracy": 100}
        )

        self.assertIn("#2/3", signal_text)
        self.assertIn("23:25", signal_text)
        self.assertIn("23:26", signal_text)
        self.assertIn("WIN", result_text)
        self.assertIn("Accuracy: <b>100%</b>", result_text)
        self.assertIn("Баталгааны зураг", result_text)

    def test_projected_stats_include_pending_result(self):
        with patch.object(
            signal_bot.db,
            "stats_for_date",
            return_value={"total": 2, "pending": 1, "win": 1, "lose": 0},
        ):
            stats = signal_bot.projected_daily_stats("2026-08-25", "lose")

        self.assertEqual(stats, {"win": 1, "lose": 1, "accuracy": 50})

    def test_config_rejects_non_three_daily_limit(self):
        with (
            patch.object(signal_bot, "BOT_TOKEN", "123:abcdefghijklmnopqrstuvwxyz"),
            patch.object(signal_bot, "ADMIN_IDS", {123}),
            patch.object(signal_bot, "VIP_CHANNEL_ID", -100123),
            patch.object(signal_bot, "REFERRAL_URL", "https://example.com/ref"),
            patch.object(signal_bot, "DAILY_SIGNAL_LIMIT", 4),
            self.assertRaisesRegex(RuntimeError, "DAILY_SIGNAL_LIMIT=3"),
        ):
            signal_bot.validate_config()


class SignalBotStartTests(unittest.IsolatedAsyncioTestCase):
    async def test_start_removes_legacy_reply_keyboard_before_inline_menu(self):
        reply_text = AsyncMock()
        update = SimpleNamespace(
            effective_message=SimpleNamespace(reply_text=reply_text)
        )

        await signal_bot.start(update, SimpleNamespace())

        self.assertEqual(reply_text.await_count, 2)
        cleanup_call, welcome_call = reply_text.await_args_list
        self.assertIsInstance(cleanup_call.kwargs["reply_markup"], ReplyKeyboardRemove)
        self.assertIsInstance(welcome_call.kwargs["reply_markup"], InlineKeyboardMarkup)


if __name__ == "__main__":
    unittest.main()
