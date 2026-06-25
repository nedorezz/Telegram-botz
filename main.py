import os
import json
import logging
from datetime import datetime
from keep_alive import keep_alive
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    BotCommand,
    BotCommandScopeDefault,
    BotCommandScopeChat,
)
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ConversationHandler,
    ContextTypes,
    filters,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

REQUESTS_FILE = os.path.join(os.path.dirname(__file__), "data", "requests.json")
USERS_FILE    = os.path.join(os.path.dirname(__file__), "data", "users.json")
ADMIN_CHAT_ID = 5673371204

# ── STATES ────────────────────────────────────────────────────────────────────
PICK_LANG, PICK_SERVICE, ASK_NAME, ASK_USERNAME = range(4)

# ── TRANSLATIONS ──────────────────────────────────────────────────────────────
TR = {
    "en": {
        "welcome": (
            "👋 Hello, <b>{name}</b>!\n\n"
            "I help you order Telegram bots, landing pages, and automation scripts.\n"
            "Choose an option below 👇"
        ),
        "menu_services":  "🛠  Services",
        "menu_prices":    "💰  Prices",
        "menu_request":   "📩  Leave a Request",
        "menu_faq":       "❓  FAQ",
        "back_menu":      "🔙  Main Menu",
        "back_faq":       "🔙  Back to FAQ",

        "services_title": "🛠 <b>Services</b>",
        "services_body": (
            "\n\n"
            "🤖  <b>Telegram Bot</b> — menu, commands, buttons\n"
            "🌐  <b>Landing Page</b> — fast, mobile-ready site\n"
            "⚙️  <b>Automation Script</b> — automate any routine\n"
            "💳  <b>Bot with Payments</b> — built-in checkout\n"
            "🖥  <b>Bot with Admin Panel</b> — manage content easily\n"
            "🔧  <b>Custom Bot from Scratch</b> — any idea, any logic"
        ),
        "prices_title": "💰 <b>Prices</b>",
        "prices_body": (
            "\n\n"
            "🤖  Simple Bot             — from <b>$15</b>\n"
            "🌐  Landing Page           — from <b>$15</b>\n"
            "⚙️  Automation Script      — from <b>$20</b>\n"
            "💳  Bot with Payments      — from <b>$40</b>\n"
            "🖥  Bot with Admin Panel   — from <b>$50</b>\n"
            "🔧  Custom Bot             — from <b>$30</b>\n\n"
            "<i>Final price depends on project scope.</i>"
        ),
        "what_else": "💬 What else can I help you with?",

        # ── Request flow ──
        "pick_service": (
            "📩 <b>Leave a Request</b>\n\n"
            "Which service are you interested in?"
        ),
        "service_chosen": "✅ Service: <b>{service}</b>\n\nNow please enter your <b>name</b>:",
        "ask_username": (
            "👋 Nice to meet you, <b>{name}</b>!\n\n"
            "Enter your <b>Telegram username</b> (e.g. @username):"
        ),
        "request_done": (
            "✅ <b>Request received!</b>\n\n"
            "🛠 Service: <b>{service}</b>\n"
            "👤 Name: <b>{name}</b>\n"
            "📨 Telegram: <b>{username}</b>\n\n"
            "I'll get back to you shortly. Thank you! 🙏"
        ),
        "cancelled": "❌ Request cancelled.",

        # ── FAQ ──
        "faq_title": "❓ <b>FAQ</b>\n\nChoose a question:",
        "faq_q1": "⏱ How long does it take?",
        "faq_q2": "💳 How do I pay?",
        "faq_q3": "📂 Can you show examples?",
        "faq_q4": "🔄 What if I need changes?",
        "faq_a1": (
            "⏱ <b>How long does it take?</b>\n\n"
            "Simple bots and landing pages: <b>1–3 days</b>.\n"
            "Bots with payments or admin panels: <b>3–7 days</b>.\n"
            "Custom projects: discussed individually."
        ),
        "faq_a2": (
            "💳 <b>How do I pay?</b>\n\n"
            "Payment via <b>PayPal, card, or crypto</b>.\n"
            "<b>50%</b> upfront, <b>50%</b> after delivery."
        ),
        "faq_a3": (
            "📂 <b>Can you show examples?</b>\n\n"
            "Yes! Write to me on Telegram and I'll send you portfolio examples right away."
        ),
        "faq_a4": (
            "🔄 <b>What if I need changes?</b>\n\n"
            "Minor changes are <b>free within 7 days</b> of delivery.\n"
            "Larger changes are discussed and priced individually."
        ),

        "fun": "hello fixssw , go brawl",

        # ── Services (for buttons) ──
        "svc_bot":      "🤖 Telegram Bot",
        "svc_landing":  "🌐 Landing Page",
        "svc_auto":     "⚙️ Automation Script",
        "svc_pay":      "💳 Bot with Payments",
        "svc_admin":    "🖥 Bot with Admin Panel",
        "svc_custom":   "🔧 Custom Bot",
    },

    "ru": {
        "welcome": (
            "👋 Привет, <b>{name}</b>!\n\n"
            "Помогу заказать Telegram-бота, лендинг или скрипт автоматизации.\n"
            "Выбери нужный пункт ниже 👇"
        ),
        "menu_services":  "🛠  Услуги",
        "menu_prices":    "💰  Цены",
        "menu_request":   "📩  Оставить заявку",
        "menu_faq":       "❓  Вопросы и ответы",
        "back_menu":      "🔙  Главное меню",
        "back_faq":       "🔙  Назад к вопросам",

        "services_title": "🛠 <b>Услуги</b>",
        "services_body": (
            "\n\n"
            "🤖  <b>Telegram-бот</b> — меню, команды, кнопки\n"
            "🌐  <b>Лендинг</b> — быстрый мобильный сайт\n"
            "⚙️  <b>Скрипт автоматизации</b> — автоматизируй рутину\n"
            "💳  <b>Бот с оплатой</b> — встроенный приём платежей\n"
            "🖥  <b>Бот с админ-панелью</b> — управляй контентом\n"
            "🔧  <b>Кастомный бот</b> — любая идея, любая логика"
        ),
        "prices_title": "💰 <b>Цены</b>",
        "prices_body": (
            "\n\n"
            "🤖  Простой бот              — от <b>$15</b>\n"
            "🌐  Лендинг                  — от <b>$15</b>\n"
            "⚙️  Скрипт автоматизации     — от <b>$20</b>\n"
            "💳  Бот с оплатой            — от <b>$40</b>\n"
            "🖥  Бот с админ-панелью      — от <b>$50</b>\n"
            "🔧  Кастомный бот            — от <b>$30</b>\n\n"
            "<i>Итоговая цена зависит от объёма задачи.</i>"
        ),
        "what_else": "💬 Чем ещё могу помочь?",

        # ── Request flow ──
        "pick_service": (
            "📩 <b>Оставить заявку</b>\n\n"
            "Какая услуга вас интересует?"
        ),
        "service_chosen": "✅ Услуга: <b>{service}</b>\n\nПожалуйста, введите ваше <b>имя</b>:",
        "ask_username": (
            "👋 Приятно познакомиться, <b>{name}</b>!\n\n"
            "Введите ваш <b>Telegram-username</b> (например @username):"
        ),
        "request_done": (
            "✅ <b>Заявка принята!</b>\n\n"
            "🛠 Услуга: <b>{service}</b>\n"
            "👤 Имя: <b>{name}</b>\n"
            "📨 Telegram: <b>{username}</b>\n\n"
            "Скоро свяжусь с вами. Спасибо! 🙏"
        ),
        "cancelled": "❌ Заявка отменена.",

        # ── FAQ ──
        "faq_title": "❓ <b>Вопросы и ответы</b>\n\nВыберите вопрос:",
        "faq_q1": "⏱ Сколько времени займёт?",
        "faq_q2": "💳 Как оплатить?",
        "faq_q3": "📂 Можно посмотреть примеры?",
        "faq_q4": "🔄 Что если нужны правки?",
        "faq_a1": (
            "⏱ <b>Сколько времени займёт?</b>\n\n"
            "Простые боты и лендинги: <b>1–3 дня</b>.\n"
            "Боты с оплатой или админ-панелью: <b>3–7 дней</b>.\n"
            "Кастомные проекты: обсуждается индивидуально."
        ),
        "faq_a2": (
            "💳 <b>Как оплатить?</b>\n\n"
            "Оплата через <b>PayPal, карту или крипто</b>.\n"
            "<b>50%</b> предоплата, <b>50%</b> после сдачи."
        ),
        "faq_a3": (
            "📂 <b>Можно посмотреть примеры?</b>\n\n"
            "Да! Напишите мне в Telegram, и я сразу пришлю примеры из портфолио."
        ),
        "faq_a4": (
            "🔄 <b>Что если нужны правки?</b>\n\n"
            "Небольшие правки <b>бесплатно в течение 7 дней</b> после сдачи.\n"
            "Крупные изменения обсуждаются и оцениваются отдельно."
        ),

        "fun": "hello fixssw , go brawl",

        # ── Services (for buttons) ──
        "svc_bot":      "🤖 Telegram-бот",
        "svc_landing":  "🌐 Лендинг",
        "svc_auto":     "⚙️ Автоматизация",
        "svc_pay":      "💳 Бот с оплатой",
        "svc_admin":    "🖥 Бот с админ-панелью",
        "svc_custom":   "🔧 Кастомный бот",
    },
}

SERVICE_KEYS = ["svc_bot", "svc_landing", "svc_auto", "svc_pay", "svc_admin", "svc_custom"]
SERVICE_CB   = ["svc_bot", "svc_landing", "svc_auto", "svc_pay", "svc_admin", "svc_custom"]
FAQ_CBS      = ["faq_q1", "faq_q2", "faq_q3", "faq_q4"]


# ── HELPERS ───────────────────────────────────────────────────────────────────

def t(lang: str, key: str) -> str:
    return TR.get(lang, TR["en"]).get(key, TR["en"].get(key, ""))


def get_lang(context: ContextTypes.DEFAULT_TYPE) -> str:
    return context.user_data.get("lang", "en")


def main_menu_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(t(lang, "menu_services"), callback_data="services"),
         InlineKeyboardButton(t(lang, "menu_prices"),   callback_data="prices")],
        [InlineKeyboardButton(t(lang, "menu_request"),  callback_data="request")],
        [InlineKeyboardButton(t(lang, "menu_faq"),      callback_data="faq")],
    ])


def back_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(t(lang, "back_menu"), callback_data="back_menu")],
    ])


def faq_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(t(lang, "faq_q1"), callback_data="faq_q1")],
        [InlineKeyboardButton(t(lang, "faq_q2"), callback_data="faq_q2")],
        [InlineKeyboardButton(t(lang, "faq_q3"), callback_data="faq_q3")],
        [InlineKeyboardButton(t(lang, "faq_q4"), callback_data="faq_q4")],
        [InlineKeyboardButton(t(lang, "back_menu"), callback_data="back_menu")],
    ])


def back_faq_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(t(lang, "back_faq"),  callback_data="faq")],
        [InlineKeyboardButton(t(lang, "back_menu"), callback_data="back_menu")],
    ])


def service_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(t(lang, "svc_bot"),    callback_data="svc_bot"),
         InlineKeyboardButton(t(lang, "svc_landing"), callback_data="svc_landing")],
        [InlineKeyboardButton(t(lang, "svc_auto"),   callback_data="svc_auto"),
         InlineKeyboardButton(t(lang, "svc_pay"),    callback_data="svc_pay")],
        [InlineKeyboardButton(t(lang, "svc_admin"),  callback_data="svc_admin"),
         InlineKeyboardButton(t(lang, "svc_custom"), callback_data="svc_custom")],
        [InlineKeyboardButton(t(lang, "back_menu"),  callback_data="back_menu")],
    ])


def load_requests() -> list:
    if not os.path.exists(REQUESTS_FILE):
        return []
    with open(REQUESTS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_request(entry: dict) -> None:
    os.makedirs(os.path.dirname(REQUESTS_FILE), exist_ok=True)
    data = load_requests()
    data.append(entry)
    with open(REQUESTS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_users() -> list[int]:
    if not os.path.exists(USERS_FILE):
        return []
    with open(USERS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_user(chat_id: int) -> None:
    os.makedirs(os.path.dirname(USERS_FILE), exist_ok=True)
    users = load_users()
    if chat_id not in users:
        users.append(chat_id)
        with open(USERS_FILE, "w", encoding="utf-8") as f:
            json.dump(users, f)


# ── HANDLERS ──────────────────────────────────────────────────────────────────

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    kb = InlineKeyboardMarkup([[
        InlineKeyboardButton("🇬🇧 English", callback_data="lang_en"),
        InlineKeyboardButton("🇷🇺 Русский", callback_data="lang_ru"),
    ]])
    await update.message.reply_text(
        "🌐 Please choose your language / Выберите язык:",
        reply_markup=kb,
    )
    return PICK_LANG


async def pick_language(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    lang = "ru" if query.data == "lang_ru" else "en"
    context.user_data["lang"] = lang
    save_user(query.from_user.id)
    welcome = t(lang, "welcome").format(name=query.from_user.first_name)
    await query.message.edit_text(welcome, reply_markup=main_menu_kb(lang), parse_mode="HTML")
    return ConversationHandler.END


async def fun_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(t(get_lang(context), "fun"))


# ── Admin command ─────────────────────────────────────────────────────────────

async def admin_requests(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_user.id != ADMIN_CHAT_ID:
        return
    data = load_requests()
    if not data:
        await update.message.reply_text("📭 No requests yet.")
        return
    recent = data[-10:][::-1]
    lines = [f"📋 <b>Last {len(recent)} request(s):</b>\n"]
    for i, r in enumerate(recent, 1):
        submitted = r.get("submitted_at", "")[:16].replace("T", " ")
        lines.append(
            f"<b>#{i}</b>\n"
            f"🛠 {r.get('service', '—')}\n"
            f"👤 {r.get('name', '—')}\n"
            f"📨 {r.get('contact_username', '—')}\n"
            f"🕐 {submitted} UTC\n"
        )
    await update.message.reply_text("\n".join(lines), parse_mode="HTML")


async def cmd_stats(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_user.id != ADMIN_CHAT_ID:
        return
    data = load_requests()
    if not data:
        await update.message.reply_text("📭 No requests yet.")
        return

    SERVICE_LABELS = {
        "svc_bot":     "🤖 Telegram Bot",
        "svc_landing": "🌐 Landing Page",
        "svc_auto":    "⚙️ Automation Script",
        "svc_pay":     "💳 Bot with Payments",
        "svc_admin":   "🖥 Bot with Admin Panel",
        "svc_custom":  "🔧 Custom Bot",
    }

    counts: dict[str, int] = {}
    last_date: dict[str, str] = {}

    for r in data:
        key = r.get("service_key") or r.get("service", "unknown")
        counts[key] = counts.get(key, 0) + 1
        ts = r.get("submitted_at", "")[:10]
        if ts:
            if key not in last_date or ts > last_date[key]:
                last_date[key] = ts

    total = len(data)
    overall_last = max((r.get("submitted_at", "") for r in data), default="")[:10]

    lines = [
        f"📊 <b>Stats — {total} total request(s)</b>",
        f"🕐 Last: {overall_last or '—'}\n",
    ]

    for key in SERVICE_KEYS:
        label = SERVICE_LABELS.get(key, key)
        count = counts.get(key, 0)
        last = last_date.get(key, "—")
        bar = "█" * count + "░" * max(0, 5 - count)
        lines.append(f"{label}\n  {bar}  <b>{count}</b>  (last: {last})")

    other_total = sum(v for k, v in counts.items() if k not in SERVICE_KEYS)
    if other_total:
        lines.append(f"❓ Other\n  <b>{other_total}</b>")

    await update.message.reply_text("\n".join(lines), parse_mode="HTML")


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    is_admin = update.effective_user.id == ADMIN_CHAT_ID
    lang = get_lang(context)

    user_section = (
        "👤 <b>Commands for everyone</b>\n"
        "/start — restart the bot\n"
        "/help — show this panel\n"
    )

    admin_section = (
        "\n🔐 <b>Admin commands</b>\n"
        "/requests — last 10 requests\n"
        "/stats — requests per service\n"
        "/broadcast &lt;text&gt; — message all users\n"
    )

    text = user_section + (admin_section if is_admin else "")
    await update.message.reply_text(text, parse_mode="HTML")


async def cmd_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.effective_user.id != ADMIN_CHAT_ID:
        return
    text = " ".join(context.args).strip() if context.args else ""
    if not text:
        await update.message.reply_text(
            "Usage: /broadcast <message>\n\nExample:\n/broadcast 🎉 New service available!"
        )
        return

    users = load_users()
    if not users:
        await update.message.reply_text("📭 No users yet — nobody has started the bot.")
        return

    sent = 0
    failed = 0
    for chat_id in users:
        try:
            await context.bot.send_message(chat_id=chat_id, text=text)
            sent += 1
        except Exception:
            failed += 1

    await update.message.reply_text(
        f"📣 Broadcast done!\n\n✅ Sent: <b>{sent}</b>\n❌ Failed: <b>{failed}</b>",
        parse_mode="HTML",
    )


# ── Info screens ──────────────────────────────────────────────────────────────

async def show_services(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    lang = get_lang(context)
    await query.message.edit_text(
        t(lang, "services_title") + t(lang, "services_body"),
        reply_markup=back_kb(lang),
        parse_mode="HTML",
    )


async def show_prices(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    lang = get_lang(context)
    await query.message.edit_text(
        t(lang, "prices_title") + t(lang, "prices_body"),
        reply_markup=back_kb(lang),
        parse_mode="HTML",
    )


async def back_to_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    lang = get_lang(context)
    welcome = t(lang, "welcome").format(name=query.from_user.first_name)
    await query.message.edit_text(welcome, reply_markup=main_menu_kb(lang), parse_mode="HTML")


# ── FAQ ───────────────────────────────────────────────────────────────────────

async def show_faq(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    lang = get_lang(context)
    await query.message.edit_text(
        t(lang, "faq_title"),
        reply_markup=faq_kb(lang),
        parse_mode="HTML",
    )


async def faq_answer(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    lang = get_lang(context)
    key = query.data  # e.g. "faq_q1"
    answer_key = key.replace("_q", "_a")  # "faq_a1"
    await query.message.edit_text(
        t(lang, answer_key),
        reply_markup=back_faq_kb(lang),
        parse_mode="HTML",
    )


# ── Request conversation ──────────────────────────────────────────────────────

async def request_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    lang = get_lang(context)
    await query.message.edit_text(
        t(lang, "pick_service"),
        reply_markup=service_kb(lang),
        parse_mode="HTML",
    )
    return PICK_SERVICE


async def service_chosen(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    lang = get_lang(context)
    service_label = t(lang, query.data)
    context.user_data["service"] = service_label
    await query.message.edit_text(
        t(lang, "service_chosen").format(service=service_label),
        parse_mode="HTML",
    )
    return ASK_NAME


async def ask_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    lang = get_lang(context)
    context.user_data["name"] = update.message.text.strip()
    await update.message.reply_text(
        t(lang, "ask_username").format(name=context.user_data["name"]),
        parse_mode="HTML",
    )
    return ASK_USERNAME


async def ask_username(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    lang = get_lang(context)
    tg_username = update.message.text.strip()
    name    = context.user_data.get("name", "Unknown")
    service = context.user_data.get("service", "—")
    user    = update.effective_user

    entry = {
        "telegram_id":       user.id,
        "from_username":     user.username,
        "service":           service,
        "name":              name,
        "contact_username":  tg_username,
        "lang":              lang,
        "submitted_at":      datetime.utcnow().isoformat(),
    }
    save_request(entry)
    logger.info("New request: %s / %s / %s", service, name, tg_username)

    await update.message.reply_text(
        t(lang, "request_done").format(service=service, name=name, username=tg_username),
        parse_mode="HTML",
    )
    await update.message.reply_text(
        t(lang, "what_else"),
        reply_markup=main_menu_kb(lang),
    )

    try:
        notification = (
            "🔔 <b>New Request!</b>\n\n"
            f"🛠 Service: <b>{service}</b>\n"
            f"👤 Name: <b>{name}</b>\n"
            f"📨 Contact: <b>{tg_username}</b>\n"
            f"🆔 Telegram ID: <code>{user.id}</code>\n"
            f"🐦 Account: @{user.username or 'no username'}\n"
            f"🌐 Language: {'🇷🇺 Russian' if lang == 'ru' else '🇬🇧 English'}\n"
            f"🕐 Time: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}"
        )
        await context.bot.send_message(
            chat_id=ADMIN_CHAT_ID, text=notification, parse_mode="HTML"
        )
    except Exception as e:
        logger.error("Admin notification failed: %s", e)

    context.user_data.pop("name", None)
    context.user_data.pop("service", None)
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    lang = get_lang(context)
    await update.message.reply_text(t(lang, "cancelled"), reply_markup=main_menu_kb(lang))
    context.user_data.pop("name", None)
    context.user_data.pop("service", None)
    return ConversationHandler.END


async def post_init(application: Application) -> None:
    user_commands = [
        BotCommand("start", "🚀 Start / restart the bot"),
        BotCommand("help",  "📋 Show all commands"),
    ]
    admin_commands = user_commands + [
        BotCommand("requests",  "📥 Last 10 requests"),
        BotCommand("stats",     "📊 Requests per service"),
        BotCommand("broadcast", "📣 Message all users"),
    ]
    await application.bot.set_my_commands(user_commands, scope=BotCommandScopeDefault())
    await application.bot.set_my_commands(
        admin_commands, scope=BotCommandScopeChat(chat_id=ADMIN_CHAT_ID)
    )


# ── MAIN ──────────────────────────────────────────────────────────────────────

def main() -> None:
    keep_alive()

    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        raise RuntimeError("TELEGRAM_BOT_TOKEN is not set")

    app = Application.builder().token(token).post_init(post_init).build()

    # Language selection conversation
    lang_conv = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            PICK_LANG: [CallbackQueryHandler(pick_language, pattern="^lang_(en|ru)$")],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        per_chat=True, per_user=True, per_message=False,
    )

    # Request conversation: service → name → username
    svc_pattern = "^(" + "|".join(SERVICE_CB) + ")$"
    request_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(request_start, pattern="^request$")],
        states={
            PICK_SERVICE: [CallbackQueryHandler(service_chosen, pattern=svc_pattern),
                           CallbackQueryHandler(back_to_menu, pattern="^back_menu$")],
            ASK_NAME:     [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_name)],
            ASK_USERNAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_username)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        per_chat=True, per_user=True, per_message=False,
    )

    faq_pattern = "^(" + "|".join(FAQ_CBS) + ")$"

    app.add_handler(lang_conv)
    app.add_handler(CommandHandler("help",      cmd_help))
    app.add_handler(CommandHandler("f",         fun_command))
    app.add_handler(CommandHandler("requests",  admin_requests))
    app.add_handler(CommandHandler("stats",     cmd_stats))
    app.add_handler(CommandHandler("broadcast", cmd_broadcast))
    app.add_handler(CallbackQueryHandler(show_services, pattern="^services$"))
    app.add_handler(CallbackQueryHandler(show_prices,   pattern="^prices$"))
    app.add_handler(CallbackQueryHandler(show_faq,      pattern="^faq$"))
    app.add_handler(CallbackQueryHandler(faq_answer,    pattern=faq_pattern))
    app.add_handler(CallbackQueryHandler(back_to_menu,  pattern="^back_menu$"))
    app.add_handler(request_conv)

    logger.info("Bot is starting…")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
