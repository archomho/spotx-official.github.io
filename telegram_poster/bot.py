import asyncio
import logging
from telegram import Bot
from telegram.error import TelegramError

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# ===== הגדרות - מלא כאן =====
BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"  # הכנס את ה-Token שקיבלת מ-BotFather

# רשימת הקבוצות שלך (ID או @username)
GROUPS = [
    "@your_group_1",
    "@your_group_2",
    # הוסף עוד קבוצות כאן
]

# ===== תוכן המודעה =====
AD_MESSAGE = """
🚀 **ביטקוין ומטבעות קריפטו - הזדמנות שלא תחזור!**

💰 השקע חכם, השקע בקריפטו
📈 מסחר יומי | ניתוח שוק | טיפים מקצועיים

🔥 הצטרף עכשיו וקבל ניתוח שוק חינם!

📲 צור קשר: @your_contact
🌐 אתר: your-website.com
"""

# ===== הגדרות תזמון =====
DELAY_BETWEEN_MESSAGES = 2  # שניות בין הודעה להודעה (למניעת חסימה)


async def post_to_all_groups():
    bot = Bot(token=BOT_TOKEN)

    logger.info(f"מתחיל לפרסם ב-{len(GROUPS)} קבוצות...")

    success_count = 0
    fail_count = 0

    for group in GROUPS:
        try:
            await bot.send_message(
                chat_id=group,
                text=AD_MESSAGE,
                parse_mode="Markdown"
            )
            logger.info(f"✅ נשלח בהצלחה ל: {group}")
            success_count += 1
        except TelegramError as e:
            logger.error(f"❌ שגיאה בשליחה ל-{group}: {e}")
            fail_count += 1

        await asyncio.sleep(DELAY_BETWEEN_MESSAGES)

    logger.info(f"\n📊 סיכום: {success_count} הצליחו, {fail_count} נכשלו")


if __name__ == "__main__":
    asyncio.run(post_to_all_groups())
