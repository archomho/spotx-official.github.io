"""Telegram News Bot — main entry point."""
import asyncio
import logging
import os
from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes,
    MessageHandler,
    filters,
)
from apscheduler.schedulers.asyncio import AsyncIOScheduler

import storage
import fetcher

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
FETCH_INTERVAL_HOURS = float(os.getenv("FETCH_INTERVAL_HOURS", "6"))

logging.basicConfig(
    format="%(asctime)s [%(levelname)s] %(message)s",
    level=logging.INFO,
)
log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def is_admin(update: Update) -> bool:
    return update.effective_user and update.effective_user.id == ADMIN_ID


def admin_only(func):
    async def wrapper(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        if not is_admin(update):
            await update.message.reply_text("⛔ פקודה זו זמינה למנהל בלבד.")
            return
        return await func(update, ctx)
    wrapper.__name__ = func.__name__
    return wrapper


async def publish_article(app: Application, article: dict) -> None:
    """Send one article to all registered groups."""
    groups = storage.get_groups()
    if not groups:
        return

    text = (
        f"📰 *{_esc(article['title'])}*\n\n"
        f"{_esc(article['summary'])}\n\n"
        f"🔗 [קרא עוד]({article['url']})\n"
        f"📡 _מקור: {_esc(article['source'])}_"
    )
    storage.mark_seen(article["url"])

    for chat_id in groups:
        try:
            await app.bot.send_message(
                chat_id=chat_id,
                text=text,
                parse_mode="MarkdownV2",
                disable_web_page_preview=False,
            )
        except Exception as e:
            log.warning(f"Failed to send to {chat_id}: {e}")


def _esc(text: str) -> str:
    """Escape MarkdownV2 special characters."""
    special = r"\_*[]()~`>#+-=|{}.!"
    return "".join(f"\\{c}" if c in special else c for c in str(text))


async def run_scheduled_fetch(app: Application) -> None:
    log.info("Running scheduled fetch...")
    articles = fetcher.fetch_new_articles()
    log.info(f"Found {len(articles)} new articles")
    for article in articles:
        await publish_article(app, article)


# ---------------------------------------------------------------------------
# /start
# ---------------------------------------------------------------------------

async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    text = (
        "👋 *בוט חדשות טלגרם*\n\n"
        "הבוט מפרסם חדשות מ\\-RSS לקבוצות שלך אוטומטית\\.\n\n"
        "*פקודות מנהל:*\n"
        "/addgroup — הוסף קבוצה לרשימת הפרסום\n"
        "/removegroup — הסר קבוצה\n"
        "/listgroups — הצג קבוצות רשומות\n"
        "/addfeed — הוסף פיד RSS\n"
        "/removefeed — הסר פיד\n"
        "/listfeeds — הצג פידים\n"
        "/fetchnow — שלוף ופרסם חדשות עכשיו\n"
        "/postnews — פרסם ידני לכל הקבוצות\n"
        "/status — מצב הבוט"
    )
    await update.message.reply_text(text, parse_mode="MarkdownV2")


# ---------------------------------------------------------------------------
# group management
# ---------------------------------------------------------------------------

@admin_only
async def cmd_addgroup(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if ctx.args:
        try:
            chat_id = int(ctx.args[0])
        except ValueError:
            await update.message.reply_text("❌ מזהה קבוצה לא תקין. השתמש במספר שלם (למשל: -1001234567890)")
            return
        added = storage.add_group(chat_id)
        msg = f"✅ קבוצה {chat_id} נוספה." if added else f"⚠️ קבוצה {chat_id} כבר קיימת."
        await update.message.reply_text(msg)
    else:
        # הוסף את הצ'אט הנוכחי
        chat_id = update.effective_chat.id
        added = storage.add_group(chat_id)
        name = update.effective_chat.title or str(chat_id)
        msg = f"✅ הצ'אט הנוכחי נוסף: *{name}* (`{chat_id}`)" if added else f"⚠️ הצ'אט הזה כבר רשום."
        await update.message.reply_text(msg, parse_mode="Markdown")


@admin_only
async def cmd_removegroup(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    groups = storage.get_groups()
    if not groups:
        await update.message.reply_text("אין קבוצות רשומות.")
        return
    if ctx.args:
        try:
            chat_id = int(ctx.args[0])
            removed = storage.remove_group(chat_id)
            msg = f"✅ קבוצה {chat_id} הוסרה." if removed else f"⚠️ קבוצה {chat_id} לא נמצאה."
            await update.message.reply_text(msg)
        except ValueError:
            await update.message.reply_text("❌ מזהה לא תקין.")
    else:
        buttons = [
            [InlineKeyboardButton(str(gid), callback_data=f"rmgroup:{gid}")]
            for gid in groups
        ]
        await update.message.reply_text(
            "בחר קבוצה להסרה:", reply_markup=InlineKeyboardMarkup(buttons)
        )


@admin_only
async def cmd_listgroups(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    groups = storage.get_groups()
    if not groups:
        await update.message.reply_text("אין קבוצות רשומות עדיין.\nהשתמש ב-/addgroup להוספה.")
        return
    lines = "\n".join(f"• `{g}`" for g in groups)
    await update.message.reply_text(f"📋 *קבוצות רשומות:*\n{lines}", parse_mode="Markdown")


# ---------------------------------------------------------------------------
# feed management
# ---------------------------------------------------------------------------

@admin_only
async def cmd_addfeed(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if not ctx.args:
        await update.message.reply_text(
            "שלח את כתובת פיד ה-RSS:\n`/addfeed https://example.com/rss`",
            parse_mode="Markdown",
        )
        return
    url = ctx.args[0]
    # בדיקה בסיסית
    if not url.startswith("http"):
        await update.message.reply_text("❌ כתובת לא תקינה. חייבת להתחיל ב-http/https")
        return
    added = storage.add_feed(url)
    msg = f"✅ פיד נוסף:\n`{url}`" if added else f"⚠️ פיד זה כבר קיים."
    await update.message.reply_text(msg, parse_mode="Markdown")


@admin_only
async def cmd_removefeed(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    feeds = storage.get_feeds()
    if not feeds:
        await update.message.reply_text("אין פידים רשומים.")
        return
    if ctx.args:
        url = ctx.args[0]
        removed = storage.remove_feed(url)
        msg = f"✅ פיד הוסר." if removed else "⚠️ פיד לא נמצא."
        await update.message.reply_text(msg)
    else:
        buttons = [
            [InlineKeyboardButton(f"❌ {u[:40]}", callback_data=f"rmfeed:{i}")]
            for i, u in enumerate(feeds)
        ]
        await update.message.reply_text(
            "בחר פיד להסרה:", reply_markup=InlineKeyboardMarkup(buttons)
        )


@admin_only
async def cmd_listfeeds(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    feeds = storage.get_feeds()
    if not feeds:
        await update.message.reply_text("אין פידים רשומים עדיין.\nהשתמש ב-/addfeed להוספה.")
        return
    lines = "\n".join(f"{i+1}. `{u}`" for i, u in enumerate(feeds))
    await update.message.reply_text(f"📡 *פידים רשומים:*\n{lines}", parse_mode="Markdown")


# ---------------------------------------------------------------------------
# fetch & publish
# ---------------------------------------------------------------------------

@admin_only
async def cmd_fetchnow(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    feeds = storage.get_feeds()
    groups = storage.get_groups()
    if not feeds:
        await update.message.reply_text("⚠️ אין פידים רשומים. הוסף עם /addfeed")
        return
    if not groups:
        await update.message.reply_text("⚠️ אין קבוצות רשומות. הוסף עם /addgroup")
        return

    msg = await update.message.reply_text("⏳ שולף חדשות...")
    articles = fetcher.fetch_new_articles()
    if not articles:
        await msg.edit_text("✅ אין חדשות חדשות כרגע.")
        return

    await msg.edit_text(f"📤 מפרסם {len(articles)} כתבות...")
    for article in articles:
        await publish_article(ctx.application, article)

    await msg.edit_text(f"✅ פורסמו {len(articles)} כתבות לכל הקבוצות.")


@admin_only
async def cmd_postnews(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    """פרסם ידנית טקסט לכל הקבוצות."""
    if not ctx.args:
        await update.message.reply_text(
            "שלח את ההודעה לפרסום:\n`/postnews טקסט ההודעה כאן`",
            parse_mode="Markdown",
        )
        return

    text = " ".join(ctx.args)
    groups = storage.get_groups()
    if not groups:
        await update.message.reply_text("⚠️ אין קבוצות רשומות.")
        return

    sent = 0
    for chat_id in groups:
        try:
            await ctx.bot.send_message(chat_id=chat_id, text=text)
            sent += 1
        except Exception as e:
            log.warning(f"Failed to send to {chat_id}: {e}")

    await update.message.reply_text(f"✅ הודעה נשלחה ל-{sent}/{len(groups)} קבוצות.")


# ---------------------------------------------------------------------------
# status
# ---------------------------------------------------------------------------

@admin_only
async def cmd_status(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    groups = storage.get_groups()
    feeds = storage.get_feeds()
    text = (
        f"📊 *מצב הבוט*\n\n"
        f"👥 קבוצות: {len(groups)}\n"
        f"📡 פידים: {len(feeds)}\n"
        f"⏱ מרווח שליפה: כל {FETCH_INTERVAL_HOURS} שעות\n\n"
        f"{'✅ הבוט פעיל' if groups and feeds else '⚠️ הגדר קבוצות ופידים כדי להתחיל'}"
    )
    await update.message.reply_text(text, parse_mode="Markdown")


# ---------------------------------------------------------------------------
# callback queries (inline buttons)
# ---------------------------------------------------------------------------

async def handle_callback(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()

    if not is_admin(update):
        await query.edit_message_text("⛔ אין הרשאה.")
        return

    data = query.data
    if data.startswith("rmgroup:"):
        chat_id = int(data.split(":")[1])
        storage.remove_group(chat_id)
        await query.edit_message_text(f"✅ קבוצה {chat_id} הוסרה.")

    elif data.startswith("rmfeed:"):
        idx = int(data.split(":")[1])
        feeds = storage.get_feeds()
        if 0 <= idx < len(feeds):
            url = feeds[idx]
            storage.remove_feed(url)
            await query.edit_message_text(f"✅ פיד הוסר:\n`{url}`", parse_mode="Markdown")
        else:
            await query.edit_message_text("⚠️ פיד לא נמצא.")


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def main() -> None:
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN חסר — הגדר בקובץ .env")
    if not ADMIN_ID:
        raise ValueError("ADMIN_ID חסר — הגדר בקובץ .env")

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_start))
    app.add_handler(CommandHandler("addgroup", cmd_addgroup))
    app.add_handler(CommandHandler("removegroup", cmd_removegroup))
    app.add_handler(CommandHandler("listgroups", cmd_listgroups))
    app.add_handler(CommandHandler("addfeed", cmd_addfeed))
    app.add_handler(CommandHandler("removefeed", cmd_removefeed))
    app.add_handler(CommandHandler("listfeeds", cmd_listfeeds))
    app.add_handler(CommandHandler("fetchnow", cmd_fetchnow))
    app.add_handler(CommandHandler("postnews", cmd_postnews))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(CallbackQueryHandler(handle_callback))

    # scheduler
    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        run_scheduled_fetch,
        "interval",
        hours=FETCH_INTERVAL_HOURS,
        args=[app],
        id="news_fetch",
    )

    async def on_startup(application: Application) -> None:
        scheduler.start()
        log.info(f"Scheduler started — fetching every {FETCH_INTERVAL_HOURS}h")

    async def on_shutdown(application: Application) -> None:
        scheduler.shutdown(wait=False)

    app.post_init = on_startup
    app.post_shutdown = on_shutdown

    log.info("Bot starting...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
