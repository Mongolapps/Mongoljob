import asyncio
import logging
import os
import re
from datetime import datetime, timedelta, timezone
from html import escape

from dotenv import load_dotenv
from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardRemove,
    Update,
)
from telegram.constants import ParseMode
from telegram.error import TelegramError
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

import signal_database as db

load_dotenv()
logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
)
logger = logging.getLogger("signal_bot")
logging.getLogger("httpx").setLevel(logging.WARNING)

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
REFERRAL_URL = os.getenv(
    "REFERRAL_URL", "https://expertoption-track.com/149423508"
).strip()
PUBLIC_CHANNEL_ID_RAW = os.getenv("PUBLIC_CHANNEL_ID", "").strip()
VIP_CHANNEL_ID_RAW = os.getenv("VIP_CHANNEL_ID", "").strip()
DAILY_SIGNAL_LIMIT = int(os.getenv("DAILY_SIGNAL_LIMIT", "3") or 3)
VIP_INVITE_HOURS = int(os.getenv("VIP_INVITE_HOURS", "1") or 1)
MONGOLIA_TZ = timezone(timedelta(hours=8))

VERIFY_ACCOUNT, VERIFY_PROOF = range(2)

ASSETS = {
    "EURUSD": "EUR/USD",
    "GBPUSD": "GBP/USD",
    "USDJPY": "USD/JPY",
    "AUDUSD": "AUD/USD",
    "USDCAD": "USD/CAD",
    "EURJPY": "EUR/JPY",
}


def parse_admin_ids(value: str) -> set[int]:
    result: set[int] = set()
    for part in value.split(","):
        part = part.strip()
        if part.isdigit() and int(part) > 0:
            result.add(int(part))
    return result


ADMIN_IDS = parse_admin_ids(os.getenv("ADMIN_IDS") or os.getenv("ADMIN_ID", ""))


def parse_chat_id(value: str) -> int | str:
    value = value.strip()
    if re.fullmatch(r"-?\d+", value):
        return int(value)
    return value


PUBLIC_CHANNEL_ID = parse_chat_id(PUBLIC_CHANNEL_ID_RAW)
VIP_CHANNEL_ID = parse_chat_id(VIP_CHANNEL_ID_RAW)


def validate_config() -> None:
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN тохируулаагүй байна")
    if not re.fullmatch(r"\d+:[A-Za-z0-9_-]{20,}", BOT_TOKEN):
        raise RuntimeError("BOT_TOKEN буруу форматтай байна")
    if not ADMIN_IDS:
        raise RuntimeError("ADMIN_ID эсвэл ADMIN_IDS тохируулаагүй байна")
    if not VIP_CHANNEL_ID:
        raise RuntimeError("VIP_CHANNEL_ID тохируулаагүй байна")
    if DAILY_SIGNAL_LIMIT != 3:
        raise RuntimeError("Энэ хувилбарт DAILY_SIGNAL_LIMIT=3 байх ёстой")
    if not REFERRAL_URL.startswith("https://"):
        raise RuntimeError("REFERRAL_URL нь https холбоос байх ёстой")


def is_admin(user_id: int | None) -> bool:
    return bool(user_id and user_id in ADMIN_IDS)


def local_now() -> datetime:
    return datetime.now(MONGOLIA_TZ)


def today_key(now: datetime | None = None) -> str:
    return (now or local_now()).date().isoformat()


def clock(value: str | datetime) -> str:
    parsed = datetime.fromisoformat(value) if isinstance(value, str) else value
    return parsed.astimezone(MONGOLIA_TZ).strftime("%H:%M")


def screenshot_from_update(update: Update) -> tuple[str, str] | None:
    message = update.effective_message
    if not message:
        return None
    if message.photo:
        return message.photo[-1].file_id, "photo"
    document = message.document
    if document and (document.mime_type or "").startswith("image/"):
        return document.file_id, "document"
    return None


def start_markup() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("🎁 120% BONUS АВЧ БҮРТГҮҮЛЭХ", url=REFERRAL_URL)],
            [InlineKeyboardButton("✅ Бүртгэл шалгуулах", callback_data="vip:verify")],
            [
                InlineKeyboardButton("🔐 Миний VIP эрх", callback_data="vip:status"),
                InlineKeyboardButton("ℹ️ Нөхцөл", callback_data="vip:terms"),
            ],
        ]
    )


def admin_markup() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("➕ Шинэ сигнал", callback_data="admin:new")],
            [
                InlineKeyboardButton("⏳ Идэвхтэй", callback_data="admin:open"),
                InlineKeyboardButton("📊 Статистик", callback_data="admin:stats"),
            ],
            [InlineKeyboardButton("👤 VIP хүсэлтүүд", callback_data="admin:requests")],
            [InlineKeyboardButton("📣 Referral пост", callback_data="admin:promo")],
        ]
    )


def setup_post_text(asset: str, timeframe: int) -> str:
    return (
        "📌 <b>ДАРААГИЙН АРИЛЖАА</b>\n\n"
        f"💱 <b>{escape(asset)}</b>\n"
        f"⏱ <b>{timeframe} минут</b>\n\n"
        "Сигнал удахгүй..."
    )


def signal_post_text(signal: object) -> str:
    direction_icon = "⬆" if signal["direction"] == "BUY" else "⬇"
    return (
        f"🚨 <b>VIP SIGNAL #{signal['sequence_no']}/{DAILY_SIGNAL_LIMIT}</b>\n\n"
        f"💱 {escape(signal['asset'])}\n"
        f"⏱ {signal['timeframe_minutes']} минут\n"
        f"{direction_icon} <b>{signal['direction']}</b>\n"
        f"🕒 Нээх: <b>{clock(signal['opened_at'])}</b>\n"
        f"⏳ Хаах: <b>{clock(signal['closes_at'])}</b>"
    )


def projected_daily_stats(signal_date: str, result: str) -> dict[str, int]:
    current = db.stats_for_date(signal_date)
    wins = current["win"] + (1 if result == "win" else 0)
    losses = current["lose"] + (1 if result == "lose" else 0)
    resolved = wins + losses
    return {
        "win": wins,
        "lose": losses,
        "accuracy": round(wins * 100 / resolved) if resolved else 0,
    }


def result_caption(signal: object, result: str, stats: dict[str, int]) -> str:
    result_label = result.upper()
    direction_icon = "⬆" if signal["direction"] == "BUY" else "⬇"
    result_icon = "🏆" if result == "win" else "❌"
    return (
        f"✅ <b>SIGNAL #{signal['sequence_no']}/{DAILY_SIGNAL_LIMIT} • {result_label}</b>\n\n"
        f"💱 {escape(signal['asset'])} • {signal['timeframe_minutes']} минут\n"
        f"{direction_icon} {signal['direction']}\n"
        f"{result_icon} <b>{result_label}</b>\n"
        f"🕒 {clock(signal['opened_at'])} → {clock(signal['closes_at'])}\n\n"
        f"📊 Өнөөдөр: <b>{stats['win']} WIN • {stats['lose']} LOSE</b>\n"
        f"🎯 Accuracy: <b>{stats['accuracy']}%</b>\n"
        "📸 Баталгааны зураг"
    )


def promo_text() -> str:
    return (
        "👑 <b>PRO SIGNALS VIP</b>\n\n"
        "ExpertOption-д манай referral холбоосоор бүртгүүлээд "
        "VIP private channel-д нэвтэрнэ.\n\n"
        "✅ Өдөр бүр 3 сигнал\n"
        "✅ 1–5 минутын сонголт\n"
        "✅ Screenshot нотолгоотой WIN/LOSE\n"
        "✅ Өдрийн accuracy статистик\n\n"
        "🎁 120% хүртэл бонус — үйлчилгээний нөхцөл үйлчилнэ.\n"
        "ℹ️ Энэ нь түншлэлийн холбоос. Арилжаа эрсдэлтэй."
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    # The previous job-bot version left a persistent ReplyKeyboardMarkup in
    # existing chats. Inline keyboards do not replace it, so explicitly remove
    # it before showing the signal-bot menu.
    await update.effective_message.reply_text(
        "✅ Хуучин ажлын цэс устлаа.",
        reply_markup=ReplyKeyboardRemove(),
    )
    await update.effective_message.reply_text(
        "👑 <b>PRO SIGNALS VIP</b>\n\n"
        "ExpertOption-д referral холбоосоор бүртгүүлээд "
        "өдөр бүр 3 сигнал авна.\n\n"
        "Бүртгүүлсний дараа ExpertOption ID болон screenshot-ээ "
        "ботоор шалгуулна уу.",
        parse_mode=ParseMode.HTML,
        reply_markup=start_markup(),
        disable_web_page_preview=True,
    )


async def terms_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    await query.message.reply_text(
        "ℹ️ <b>VIP нөхцөл</b>\n\n"
        "• VIP эрх нь referral бүртгэл батлагдсаны дараа нээгдэнэ.\n"
        "• Эхний хувилбарт админ affiliate dashboard-аас гараар шалгана.\n"
        "• VIP channel өдөрт дээд тал нь 3 сигнал нийтэлнэ.\n"
        "• Бонусын хэмжээ, шаардлагыг ExpertOption тогтооно.\n"
        "• Сигнал нь ашиг баталгаажуулахгүй; арилжаа алдагдлын эрсдэлтэй.",
        parse_mode=ParseMode.HTML,
    )


async def verify_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    row = db.get_vip_user(update.effective_user.id)
    if row and row["status"] == "approved":
        await query.message.reply_text(
            "✅ Таны VIP эрх баталгаажсан байна.",
            reply_markup=InlineKeyboardMarkup(
                [
                    [
                        InlineKeyboardButton(
                            "🔐 VIP урилга авах", callback_data="vip:invite"
                        )
                    ]
                ]
            ),
        )
        return ConversationHandler.END
    if row and row["status"] == "pending":
        await query.message.reply_text("⏳ Таны бүртгэлийг админ шалгаж байна.")
        return ConversationHandler.END

    context.user_data.pop("expert_account_id", None)
    await query.message.reply_text(
        "1/2 — ExpertOption account ID эсвэл бүртгэлд ашигласан "
        "таних дугаараа бичнэ үү.\n\n❌ Болих бол /cancel"
    )
    return VERIFY_ACCOUNT


async def verify_account(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    account_id = (update.effective_message.text or "").strip()
    if not 3 <= len(account_id) <= 80:
        await update.effective_message.reply_text(
            "Account ID 3–80 тэмдэгт байх ёстой. Дахин бичнэ үү."
        )
        return VERIFY_ACCOUNT
    context.user_data["expert_account_id"] = account_id
    await update.effective_message.reply_text(
        "2/2 — Referral холбоосоор бүртгүүлсэн нь харагдах screenshot-ээ "
        "зураг эсвэл image файл хэлбэрээр хавсаргана уу.\n\n"
        "❌ Болих бол /cancel"
    )
    return VERIFY_PROOF


async def verify_proof(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    proof = screenshot_from_update(update)
    if not proof:
        await update.effective_message.reply_text(
            "Зөвхөн screenshot зураг эсвэл image файл илгээнэ үү."
        )
        return VERIFY_PROOF

    file_id, proof_type = proof
    user = update.effective_user
    account_id = context.user_data.pop("expert_account_id")
    db.submit_vip_request(
        telegram_id=user.id,
        username=user.username,
        full_name=user.full_name,
        expert_account_id=account_id,
        proof_file_id=file_id,
        proof_type=proof_type,
    )

    caption = (
        "👤 <b>ШИНЭ VIP ХҮСЭЛТ</b>\n\n"
        f"Нэр: {escape(user.full_name)}\n"
        f"Telegram ID: <code>{user.id}</code>\n"
        f"Username: @{escape(user.username or 'байхгүй')}\n"
        f"ExpertOption ID: <code>{escape(account_id)}</code>"
    )
    markup = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    "✅ Батлах", callback_data=f"vip:approve:{user.id}"
                ),
                InlineKeyboardButton(
                    "❌ Татгалзах", callback_data=f"vip:reject:{user.id}"
                ),
            ]
        ]
    )
    for admin_id in ADMIN_IDS:
        try:
            if proof_type == "photo":
                await context.bot.send_photo(
                    admin_id,
                    photo=file_id,
                    caption=caption,
                    parse_mode=ParseMode.HTML,
                    reply_markup=markup,
                )
            else:
                await context.bot.send_document(
                    admin_id,
                    document=file_id,
                    caption=caption,
                    parse_mode=ParseMode.HTML,
                    reply_markup=markup,
                )
        except Exception:
            logger.exception("Could not send VIP request to admin %s", admin_id)

    await update.effective_message.reply_text(
        "✅ Хүсэлт илгээгдлээ. Админ шалгасны дараа VIP урилга ирнэ."
    )
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    draft = context.user_data.get("signal_draft") or {}
    setup_message_id = draft.get("setup_message_id")
    if setup_message_id and VIP_CHANNEL_ID:
        try:
            await context.bot.delete_message(VIP_CHANNEL_ID, setup_message_id)
        except TelegramError:
            logger.warning("Could not remove cancelled setup post %s", setup_message_id)
    context.user_data.pop("expert_account_id", None)
    context.user_data.pop("signal_draft", None)
    context.user_data.pop("result_pending", None)
    await update.effective_message.reply_text("❌ Үйлдлийг цуцаллаа.")
    return ConversationHandler.END


async def create_vip_invite(
    context: ContextTypes.DEFAULT_TYPE, telegram_id: int
) -> str:
    invite = await context.bot.create_chat_invite_link(
        chat_id=VIP_CHANNEL_ID,
        expire_date=datetime.now(timezone.utc) + timedelta(hours=VIP_INVITE_HOURS),
        member_limit=1,
        name=f"vip-{telegram_id}",
    )
    db.mark_vip_invite_created(telegram_id)
    return invite.invite_link


async def vip_status_callback(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.callback_query
    await query.answer()
    row = db.get_vip_user(update.effective_user.id)
    if not row:
        await query.message.reply_text(
            "Бүртгэл шалгуулаагүй байна.", reply_markup=start_markup()
        )
    elif row["status"] == "pending":
        await query.message.reply_text("⏳ Таны бүртгэлийг админ шалгаж байна.")
    elif row["status"] == "approved":
        await query.message.reply_text(
            "✅ VIP эрх идэвхтэй.",
            reply_markup=InlineKeyboardMarkup(
                [
                    [
                        InlineKeyboardButton(
                            "🔐 VIP урилга авах", callback_data="vip:invite"
                        )
                    ]
                ]
            ),
        )
    elif row["status"] == "rejected":
        await query.message.reply_text(
            "❌ Бүртгэл батлагдаагүй. Шинэ screenshot-аар дахин шалгуулна уу.",
            reply_markup=start_markup(),
        )
    else:
        await query.message.reply_text("VIP эрх ашиглах боломжгүй байна.")


async def vip_invite_callback(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.callback_query
    await query.answer()
    row = db.get_vip_user(update.effective_user.id)
    if not row or row["status"] != "approved":
        await query.message.reply_text("VIP эрх баталгаажаагүй байна.")
        return
    try:
        invite_url = await create_vip_invite(context, update.effective_user.id)
    except Exception:
        logger.exception("Could not create VIP invite")
        await query.message.reply_text(
            "VIP урилга үүсгэхэд алдаа гарлаа. Админд мэдэгдлээ."
        )
        return
    await query.message.reply_text(
        f"🔐 <b>VIP private channel</b>\n\n"
        f"Урилга {VIP_INVITE_HOURS} цаг хүчинтэй, нэг хүн ашиглана.",
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(
            [[InlineKeyboardButton("👑 VIP CHANNEL-Д ОРОХ", url=invite_url)]]
        ),
    )


async def vip_review_callback(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.callback_query
    if not is_admin(update.effective_user.id):
        await query.answer("Админы эрх шаардлагатай", show_alert=True)
        return
    await query.answer()
    _, action, raw_user_id = query.data.split(":", 2)
    telegram_id = int(raw_user_id)
    status = "approved" if action == "approve" else "rejected"
    changed = db.set_vip_status(telegram_id, status, update.effective_user.id)
    if not changed:
        await query.message.reply_text("Энэ хүсэлтийг өмнө нь шийдвэрлэсэн байна.")
        return

    if status == "rejected":
        await context.bot.send_message(
            telegram_id,
            "❌ Бүртгэл батлагдсангүй. Зөв account ID болон screenshot-аар "
            "дахин шалгуулна уу.",
            reply_markup=start_markup(),
        )
        await query.message.reply_text("❌ VIP хүсэлтийг татгалзлаа.")
        return

    try:
        invite_url = await create_vip_invite(context, telegram_id)
        await context.bot.send_message(
            telegram_id,
            "✅ <b>VIP ЭРХ БАТАЛГААЖЛАА</b>\n\nӨдөр бүр 3 сигнал хүлээн авна.",
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup(
                [[InlineKeyboardButton("👑 VIP CHANNEL-Д ОРОХ", url=invite_url)]]
            ),
        )
        await query.message.reply_text("✅ VIP эрх баталж, урилга илгээлээ.")
    except Exception:
        logger.exception("VIP approved but invite delivery failed")
        await query.message.reply_text(
            "✅ VIP эрх батлагдсан ч урилга үүссэнгүй. "
            "Ботод Invite Users эрх өгөөд хэрэглэгчид /start даруулна уу."
        )


async def admin_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not is_admin(update.effective_user.id):
        return
    await update.effective_message.reply_text(
        "🛠 <b>SIGNAL BOT • АДМИН</b>",
        parse_mode=ParseMode.HTML,
        reply_markup=admin_markup(),
    )


async def admin_new_signal(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    if not is_admin(update.effective_user.id):
        return
    used = db.count_signals_for_date(today_key())
    if used >= DAILY_SIGNAL_LIMIT:
        await query.message.reply_text(
            f"✅ Өнөөдрийн {DAILY_SIGNAL_LIMIT} сигнал бүгд нийтлэгдсэн."
        )
        return
    context.user_data["signal_draft"] = {}
    buttons = [
        [
            InlineKeyboardButton(label, callback_data=f"sig:asset:{key}")
            for key, label in list(ASSETS.items())[i : i + 2]
        ]
        for i in range(0, len(ASSETS), 2)
    ]
    await query.message.reply_text(
        f"📊 Asset сонгох • Өнөөдөр {used}/{DAILY_SIGNAL_LIMIT}",
        reply_markup=InlineKeyboardMarkup(buttons),
    )


async def signal_asset_callback(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.callback_query
    await query.answer()
    if not is_admin(update.effective_user.id):
        return
    key = query.data.rsplit(":", 1)[-1]
    if key not in ASSETS:
        return
    draft = context.user_data.setdefault("signal_draft", {})
    draft.clear()
    draft["asset"] = ASSETS[key]
    buttons = [
        [
            InlineKeyboardButton(f"{minute} мин", callback_data=f"sig:time:{minute}")
            for minute in range(1, 6)
        ]
    ]
    await query.edit_message_text(
        f"✅ {ASSETS[key]} сонгогдлоо\n\n⏱ Хугацаа сонгох:",
        reply_markup=InlineKeyboardMarkup(buttons),
    )


async def signal_time_callback(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.callback_query
    await query.answer()
    if not is_admin(update.effective_user.id):
        return
    draft = context.user_data.get("signal_draft") or {}
    if "asset" not in draft:
        await query.message.reply_text("Эхлээд /admin → Шинэ сигнал дарна уу.")
        return
    if db.count_signals_for_date(today_key()) >= DAILY_SIGNAL_LIMIT:
        await query.message.reply_text("Өнөөдрийн 3 сигналын хязгаар дууссан.")
        return
    timeframe = int(query.data.rsplit(":", 1)[-1])
    if not 1 <= timeframe <= 5:
        return
    draft["timeframe"] = timeframe
    setup_message = await context.bot.send_message(
        VIP_CHANNEL_ID,
        setup_post_text(draft["asset"], timeframe),
        parse_mode=ParseMode.HTML,
    )
    draft["setup_message_id"] = setup_message.message_id
    await query.edit_message_text(
        f"✅ {draft['asset']} • {timeframe} минут channel-д нийтлэгдлээ.\n\n"
        "Одоо чиглэл сонгоно уу:",
        reply_markup=InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton("⬆ BUY", callback_data="sig:direction:BUY"),
                    InlineKeyboardButton("⬇ SELL", callback_data="sig:direction:SELL"),
                ]
            ]
        ),
    )


async def signal_direction_callback(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.callback_query
    await query.answer()
    if not is_admin(update.effective_user.id):
        return
    draft = context.user_data.get("signal_draft") or {}
    if not {"asset", "timeframe", "setup_message_id"}.issubset(draft):
        await query.message.reply_text(
            "Сигналын мэдээлэл дутуу. /admin-аас дахин эхлүүлнэ үү."
        )
        return
    direction = query.data.rsplit(":", 1)[-1]
    opened = local_now().replace(second=0, microsecond=0)
    closes = opened + timedelta(minutes=draft["timeframe"])
    try:
        signal_id = db.create_signal(
            signal_date=today_key(opened),
            asset=draft["asset"],
            timeframe_minutes=draft["timeframe"],
            direction=direction,
            opened_at=opened.isoformat(),
            closes_at=closes.isoformat(),
            created_by=update.effective_user.id,
            daily_limit=DAILY_SIGNAL_LIMIT,
            setup_message_id=draft["setup_message_id"],
        )
    except db.DailySignalLimitReached:
        await query.message.reply_text("Өнөөдрийн 3 сигналын хязгаар дууссан.")
        return

    signal = db.get_signal(signal_id)
    try:
        channel_message = await context.bot.send_message(
            VIP_CHANNEL_ID,
            signal_post_text(signal),
            parse_mode=ParseMode.HTML,
        )
        db.set_signal_message(signal_id, channel_message.message_id)
    except Exception:
        db.cancel_signal(signal_id)
        try:
            await context.bot.delete_message(VIP_CHANNEL_ID, draft["setup_message_id"])
        except TelegramError:
            logger.warning(
                "Could not remove setup post after failed signal %s", signal_id
            )
        logger.exception("Could not publish signal %s", signal_id)
        await query.message.reply_text("Сигнал нийтлэхэд алдаа гарлаа.")
        return

    context.user_data.pop("signal_draft", None)
    await query.edit_message_text(
        f"✅ SIGNAL #{signal['sequence_no']}/{DAILY_SIGNAL_LIMIT} нийтлэгдлээ\n\n"
        f"{signal['asset']} • {signal['timeframe_minutes']} минут • {direction}",
        reply_markup=InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(
                        "✅ WIN", callback_data=f"sig:result:{signal_id}:win"
                    ),
                    InlineKeyboardButton(
                        "❌ LOSE", callback_data=f"sig:result:{signal_id}:lose"
                    ),
                ]
            ]
        ),
    )


async def signal_result_callback(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.callback_query
    await query.answer()
    if not is_admin(update.effective_user.id):
        return
    _, _, raw_signal_id, result = query.data.split(":", 3)
    signal_id = int(raw_signal_id)
    signal = db.get_signal(signal_id)
    if not signal or signal["status"] != "pending":
        await query.message.reply_text("Энэ сигнал аль хэдийн шийдвэрлэгдсэн байна.")
        return
    context.user_data["result_pending"] = {
        "signal_id": signal_id,
        "result": result,
    }
    await query.message.reply_text(
        f"📸 SIGNAL #{signal['sequence_no']} • {result.upper()}\n\n"
        "Баталгааны screenshot хавсаргана уу.\n"
        "Screenshot-гүй бол үр дүн нийтлэгдэхгүй.\n\n"
        "❌ Болих бол /cancel"
    )


async def result_proof_handler(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    if not is_admin(update.effective_user.id):
        return
    pending = context.user_data.get("result_pending")
    if not pending:
        return
    proof = screenshot_from_update(update)
    if not proof:
        await update.effective_message.reply_text("Screenshot зураг илгээнэ үү.")
        return
    signal = db.get_signal(pending["signal_id"])
    if not signal or signal["status"] != "pending":
        context.user_data.pop("result_pending", None)
        await update.effective_message.reply_text(
            "Энэ сигнал аль хэдийн шийдвэрлэгдсэн."
        )
        return

    file_id, proof_type = proof
    stats = projected_daily_stats(signal["signal_date"], pending["result"])
    caption = result_caption(signal, pending["result"], stats)
    try:
        if proof_type == "photo":
            result_message = await context.bot.send_photo(
                VIP_CHANNEL_ID,
                photo=file_id,
                caption=caption,
                parse_mode=ParseMode.HTML,
            )
        else:
            result_message = await context.bot.send_document(
                VIP_CHANNEL_ID,
                document=file_id,
                caption=caption,
                parse_mode=ParseMode.HTML,
            )
        db.resolve_signal(
            signal["id"],
            pending["result"],
            file_id,
            proof_type,
            result_message.message_id,
        )
    except Exception:
        logger.exception("Could not publish result for signal %s", signal["id"])
        await update.effective_message.reply_text(
            "Үр дүн нийтлэхэд алдаа гарлаа. Screenshot хадгалагдаагүй, дахин оролдоно уу."
        )
        return

    try:
        final_text = signal_post_text(signal) + (
            f"\n\n{'✅' if pending['result'] == 'win' else '❌'} "
            f"Үр дүн: <b>{pending['result'].upper()}</b>"
        )
        await context.bot.edit_message_text(
            final_text,
            chat_id=VIP_CHANNEL_ID,
            message_id=signal["signal_message_id"],
            parse_mode=ParseMode.HTML,
        )
    except TelegramError:
        logger.warning("Could not edit original signal message %s", signal["id"])

    context.user_data.pop("result_pending", None)
    remaining = max(0, DAILY_SIGNAL_LIMIT - db.count_signals_for_date(today_key()))
    await update.effective_message.reply_text(
        f"✅ {pending['result'].upper()} үр дүн screenshot-тай нийтлэгдлээ.\n"
        f"⏳ Өнөөдөр {remaining} сигнал үлдсэн.",
        reply_markup=admin_markup(),
    )


async def admin_open_callback(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.callback_query
    await query.answer()
    if not is_admin(update.effective_user.id):
        return
    signals = db.list_open_signals()
    if not signals:
        await query.message.reply_text("Идэвхтэй сигнал алга.")
        return
    for signal in signals:
        await query.message.reply_text(
            signal_post_text(signal),
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup(
                [
                    [
                        InlineKeyboardButton(
                            "✅ WIN", callback_data=f"sig:result:{signal['id']}:win"
                        ),
                        InlineKeyboardButton(
                            "❌ LOSE", callback_data=f"sig:result:{signal['id']}:lose"
                        ),
                    ]
                ]
            ),
        )


async def admin_stats_callback(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.callback_query
    await query.answer()
    if not is_admin(update.effective_user.id):
        return
    daily = db.stats_for_date(today_key())
    overall = db.overall_signal_stats()
    vip = db.vip_counts()
    await query.message.reply_text(
        "📊 <b>SIGNAL BOT СТАТИСТИК</b>\n\n"
        f"<b>Өнөөдөр</b>\n"
        f"Сигнал: {daily['total']}/{DAILY_SIGNAL_LIMIT}\n"
        f"WIN: {daily['win']} • LOSE: {daily['lose']}\n"
        f"Accuracy: {daily['accuracy']}%\n\n"
        f"<b>Нийт</b>\n"
        f"Сигнал: {overall['total']}\n"
        f"WIN: {overall['win']} • LOSE: {overall['lose']}\n"
        f"Accuracy: {overall['accuracy']}%\n\n"
        f"<b>VIP</b>\n"
        f"Батлагдсан: {vip['approved']}\n"
        f"Хүлээгдэж буй: {vip['pending']}",
        parse_mode=ParseMode.HTML,
    )


async def admin_requests_callback(
    update: Update, context: ContextTypes.DEFAULT_TYPE
) -> None:
    query = update.callback_query
    await query.answer()
    if not is_admin(update.effective_user.id):
        return
    rows = db.list_pending_vip_requests()
    if not rows:
        await query.message.reply_text("Хүлээгдэж буй VIP хүсэлт алга.")
        return
    for row in rows:
        caption = (
            "👤 <b>VIP ХҮСЭЛТ</b>\n\n"
            f"Нэр: {escape(row['full_name'])}\n"
            f"Telegram ID: <code>{row['telegram_id']}</code>\n"
            f"ExpertOption ID: <code>{escape(row['expert_account_id'])}</code>"
        )
        markup = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton(
                        "✅ Батлах", callback_data=f"vip:approve:{row['telegram_id']}"
                    ),
                    InlineKeyboardButton(
                        "❌ Татгалзах", callback_data=f"vip:reject:{row['telegram_id']}"
                    ),
                ]
            ]
        )
        if row["proof_type"] == "photo":
            await context.bot.send_photo(
                update.effective_chat.id,
                photo=row["proof_file_id"],
                caption=caption,
                parse_mode=ParseMode.HTML,
                reply_markup=markup,
            )
        else:
            await context.bot.send_document(
                update.effective_chat.id,
                document=row["proof_file_id"],
                caption=caption,
                parse_mode=ParseMode.HTML,
                reply_markup=markup,
            )


async def publish_promo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    if not is_admin(update.effective_user.id):
        return
    if not PUBLIC_CHANNEL_ID:
        await query.message.reply_text("PUBLIC_CHANNEL_ID тохируулаагүй байна.")
        return
    message = await context.bot.send_message(
        PUBLIC_CHANNEL_ID,
        promo_text(),
        parse_mode=ParseMode.HTML,
        disable_web_page_preview=True,
        reply_markup=InlineKeyboardMarkup(
            [[InlineKeyboardButton("🎁 120% BONUS АВАХ", url=REFERRAL_URL)]]
        ),
    )
    await query.message.reply_text(
        f"✅ Referral пост нийтлэгдлээ • Message #{message.message_id}"
    )


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.exception("Unhandled error", exc_info=context.error)
    if isinstance(update, Update) and update.effective_message:
        try:
            await update.effective_message.reply_text(
                "Түр алдаа гарлаа. Дахин оролдоно уу."
            )
        except Exception:
            logger.exception("Could not notify user")


def build_app() -> Application:
    validate_config()
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin_command))
    app.add_handler(CommandHandler("cancel", cancel))
    app.add_handler(
        ConversationHandler(
            entry_points=[CallbackQueryHandler(verify_start, pattern=r"^vip:verify$")],
            states={
                VERIFY_ACCOUNT: [
                    MessageHandler(filters.TEXT & ~filters.COMMAND, verify_account)
                ],
                VERIFY_PROOF: [
                    MessageHandler(filters.PHOTO | filters.Document.IMAGE, verify_proof)
                ],
            },
            fallbacks=[CommandHandler("cancel", cancel)],
            allow_reentry=True,
        )
    )
    app.add_handler(CallbackQueryHandler(terms_callback, pattern=r"^vip:terms$"))
    app.add_handler(CallbackQueryHandler(vip_status_callback, pattern=r"^vip:status$"))
    app.add_handler(CallbackQueryHandler(vip_invite_callback, pattern=r"^vip:invite$"))
    app.add_handler(
        CallbackQueryHandler(vip_review_callback, pattern=r"^vip:(approve|reject):\d+$")
    )
    app.add_handler(CallbackQueryHandler(admin_new_signal, pattern=r"^admin:new$"))
    app.add_handler(CallbackQueryHandler(admin_open_callback, pattern=r"^admin:open$"))
    app.add_handler(
        CallbackQueryHandler(admin_stats_callback, pattern=r"^admin:stats$")
    )
    app.add_handler(
        CallbackQueryHandler(admin_requests_callback, pattern=r"^admin:requests$")
    )
    app.add_handler(CallbackQueryHandler(publish_promo, pattern=r"^admin:promo$"))
    app.add_handler(
        CallbackQueryHandler(signal_asset_callback, pattern=r"^sig:asset:[A-Z]+$")
    )
    app.add_handler(
        CallbackQueryHandler(signal_time_callback, pattern=r"^sig:time:[1-5]$")
    )
    app.add_handler(
        CallbackQueryHandler(
            signal_direction_callback, pattern=r"^sig:direction:(BUY|SELL)$"
        )
    )
    app.add_handler(
        CallbackQueryHandler(
            signal_result_callback, pattern=r"^sig:result:\d+:(win|lose)$"
        )
    )
    app.add_handler(
        MessageHandler(filters.PHOTO | filters.Document.IMAGE, result_proof_handler)
    )
    app.add_error_handler(error_handler)
    return app


if __name__ == "__main__":
    validate_config()
    db.init_db()
    logger.info("Signal Bot started")
    asyncio.set_event_loop(asyncio.new_event_loop())
    build_app().run_polling(drop_pending_updates=True)
