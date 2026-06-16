#!/usr/bin/env python3
"""
Telegram Crypto Group Promotion Script
מטרה: שיפור דירוג וחשיפה של קבוצות/ערוצים בטלגרם בנושא קריפטו
"""

import asyncio
import time
import random
from datetime import datetime, timedelta
from typing import Optional

try:
    from pyrogram import Client
    from pyrogram.errors import FloodWait, UserBannedInChannel
except ImportError:
    print("התקן pyrogram: pip install pyrogram tgcrypto")
    exit(1)

# ─── הגדרות ────────────────────────────────────────────────────────────────
API_ID     = "YOUR_API_ID"       # https://my.telegram.org → API development tools
API_HASH   = "YOUR_API_HASH"
PHONE      = "+972XXXXXXXXX"

# הערוצים / קבוצות שלך (username ללא @)
MY_CHANNELS = [
    "your_crypto_channel_1",
    "your_crypto_channel_2",
]

# קבוצות ציבוריות רלוונטיות לפרסום (לא ספאם – רק קבוצות שמאפשרות פרסום)
TARGET_GROUPS = [
    "crypto_news_heb",
    "bitcoin_israel",
    # הוסף קבוצות רלוונטיות כאן
]

# ─── תוכן שיווקי ────────────────────────────────────────────────────────────
PROMO_TEMPLATES = [
    """🚀 **ניתוח קריפטו יומי** – הצטרפו לערוץ {channel}!
📊 ניתוחים טכניים מדי יום
💡 סיגנלים חינמיים
🔥 עדכוני שוק בזמן אמת
👉 {link}
#קריפטו #Bitcoin #Crypto #BTC #ETH""",

    """💎 **רוצים להיות צעד אחד לפני השוק?**
הצטרפו ל-{channel} – הקהילה הגדולה ביותר לקריפטו בעברית!
✅ ניתוחים מקצועיים
✅ אינדיקטורים מתקדמים
✅ קהילה תומכת
🔗 {link}
#DeFi #Altcoins #Web3 #Blockchain""",

    """📈 **{channel}** – המקום הטוב ביותר לקריפטו!
🌟 +{members}K חברים כבר איתנו
⚡ עדכונים 24/7
📱 הצטרפו עכשיו: {link}
#קריפטו #crypto #BTC #ETH #USDT #DeFi""",

    """🔥 **ניתוח שבועי: BTC, ETH ועוד!**
הגיע הזמן להצטרף ל-{channel}
✔ ניתוחי מחיר יומיים
✔ כניסות ויציאות מומלצות
✔ הכל בחינם!
📲 {link}
#Bitcoin #Ethereum #Crypto #Trading #קריפטו""",
]

CRYPTO_HASHTAGS = [
    "#קריפטו", "#Bitcoin", "#Ethereum", "#BTC", "#ETH",
    "#DeFi", "#Web3", "#Blockchain", "#Altcoin", "#Crypto",
    "#NFT", "#USDT", "#Binance", "#Trading", "#CryptoNews",
    "#קריפטואינסיידר", "#השקעות", "#פיננסים",
]

# ─── לוח תוכן שבועי ─────────────────────────────────────────────────────────
WEEKLY_CONTENT = {
    0: "📊 פתיחת שבוע – סקירת מגמות: {topic}",
    1: "🔍 ניתוח טכני מעמיק: {topic}",
    2: "💡 טיפ השבוע: {topic}",
    3: "📰 חדשות חמות מעולם הקריפטו",
    4: "🚀 AltSeason Watch – מעקב אלטקוינים",
    5: "📈 סיכום שבועי ומבט קדימה",
    6: "🎯 הכנה לשבוע הבא – מה לצפות?",
}

CRYPTO_TOPICS = [
    "ביטקוין ויעדי מחיר לטווח קצר",
    "איתריום ועדכוני Proof of Stake",
    "DeFi: הפרוטוקולים החמים של השבוע",
    "Stablecoins – להישאר יציבים בשוק תנודתי",
    "NFTs ועתיד הנכסים הדיגיטליים",
    "Altcoin Gems – מטבעות שכדאי לעקוב",
    "ניהול סיכונים וסייזינג פוזיציות",
    "ניתוח On-Chain ומה הנתונים אומרים",
]

# ─── פונקציות ───────────────────────────────────────────────────────────────

async def get_channel_info(client: Client, username: str) -> dict:
    """מחזיר מידע על ערוץ/קבוצה."""
    try:
        chat = await client.get_chat(username)
        return {
            "title": chat.title,
            "members": getattr(chat, "members_count", 0) or 0,
            "username": username,
            "link": f"https://t.me/{username}",
        }
    except Exception as e:
        print(f"  שגיאה בקבלת מידע על {username}: {e}")
        return {"title": username, "members": 0, "username": username,
                "link": f"https://t.me/{username}"}


def build_promo_message(channel_info: dict) -> str:
    """בונה הודעת פרסום עם template אקראי."""
    template = random.choice(PROMO_TEMPLATES)
    members_k = round(channel_info["members"] / 1000, 1) if channel_info["members"] else "?"
    return template.format(
        channel=channel_info["title"],
        link=channel_info["link"],
        members=members_k,
    )


def build_daily_post(channel_info: dict) -> str:
    """בונה פוסט יומי לפי יום בשבוע."""
    day = datetime.now().weekday()
    topic = random.choice(CRYPTO_TOPICS)
    header = WEEKLY_CONTENT[day].format(topic=topic)
    tags = " ".join(random.sample(CRYPTO_HASHTAGS, 6))
    return (
        f"{header}\n\n"
        f"📌 הצטרפו ל-{channel_info['title']}: {channel_info['link']}\n\n"
        f"{tags}"
    )


async def safe_send(client: Client, chat: str, text: str, delay: float = 2.0):
    """שולח הודעה עם טיפול בהגבלות flood."""
    try:
        await client.send_message(chat, text, disable_web_page_preview=False)
        print(f"  ✅ נשלח ל-{chat}")
        await asyncio.sleep(delay)
    except FloodWait as e:
        print(f"  ⏳ הגבלת flood – ממתין {e.value} שניות...")
        await asyncio.sleep(e.value + 5)
        await client.send_message(chat, text)
    except UserBannedInChannel:
        print(f"  ⛔ חסום ב-{chat} – מדלג")
    except Exception as e:
        print(f"  ❌ שגיאה בשליחה ל-{chat}: {e}")


async def post_to_own_channels(client: Client, channels: list):
    """מפרסם פוסט יומי בערוצים שלך."""
    print("\n📢 מפרסם בערוצים שלי...")
    for ch in channels:
        info = await get_channel_info(client, ch)
        post = build_daily_post(info)
        await safe_send(client, ch, post, delay=3.0)


async def promote_in_groups(client: Client, my_channels: list, target_groups: list):
    """מפרסם פרסומות בקבוצות ציבוריות רלוונטיות."""
    print("\n🎯 מפרסם בקבוצות חיצוניות...")
    channel_infos = []
    for ch in my_channels:
        info = await get_channel_info(client, ch)
        channel_infos.append(info)

    for group in target_groups:
        info = random.choice(channel_infos)
        msg = build_promo_message(info)
        await safe_send(client, group, msg, delay=random.uniform(30, 60))


async def optimize_search_ranking(client: Client, channels: list):
    """
    טיפים לשיפור דירוג בחיפוש טלגרם:
    - שם ערוץ עם מילות מפתח
    - תיאור מפורט עם hashtags
    - פרסום קבוע (אלגוריתם טלגרם מעדיף ערוצים פעילים)
    - מספר חברים גבוה
    """
    print("\n🔍 בדיקת אופטימיזציה לחיפוש...")
    for ch in channels:
        info = await get_channel_info(client, ch)
        members = info.get("members", 0)
        print(f"\n  ערוץ: {info['title']} (@{ch})")
        print(f"  חברים: {members:,}")
        print(f"  קישור: {info['link']}")

        tips = []
        if members < 1000:
            tips.append("➕ הגדל חברים ל-1K+ לדירוג ראשוני")
        if members < 5000:
            tips.append("🚀 5K+ חברים = הופעה בחיפוש עצמאי")
        tips.append("📝 וודא שם ערוץ מכיל: קריפטו, Bitcoin, Crypto")
        tips.append("📋 הוסף תיאור מפורט עם מילות מפתח")
        tips.append("⏰ פרסם לפחות 3-5 פוסטים ביום")
        tips.append("🔗 שתף ערוצים בינם לבין עצמם")
        tips.append("📊 השתמש בpoll וreactions לאינטראקציה")

        for tip in tips:
            print(f"     {tip}")


async def schedule_campaign(client: Client, my_channels: list, target_groups: list,
                             posts_per_day: int = 3, duration_hours: int = 24):
    """מריץ קמפיין פרסום מתוזמן."""
    print(f"\n⏰ מתחיל קמפיין – {posts_per_day} פוסטים ב-{duration_hours} שעות")
    interval = (duration_hours * 3600) / posts_per_day
    end_time = time.time() + duration_hours * 3600

    round_num = 1
    while time.time() < end_time:
        print(f"\n─── סבב {round_num} ───")
        await post_to_own_channels(client, my_channels)
        if target_groups:
            await promote_in_groups(client, my_channels, target_groups)
        next_run = datetime.now() + timedelta(seconds=interval)
        print(f"  ⏳ פרסום הבא: {next_run.strftime('%H:%M:%S')}")
        await asyncio.sleep(interval)
        round_num += 1


# ─── Main ────────────────────────────────────────────────────────────────────

async def main():
    print("=" * 55)
    print("  Telegram Crypto Promotion Bot")
    print("=" * 55)

    async with Client("crypto_promo_session",
                      api_id=API_ID,
                      api_hash=API_HASH,
                      phone_number=PHONE) as app:

        print("\nבחר פעולה:")
        print("  1. פרסם בערוצים שלי (פוסט יומי)")
        print("  2. קידום בקבוצות חיצוניות")
        print("  3. הרץ קמפיין מלא (24 שעות)")
        print("  4. בדוק אופטימיזציה לחיפוש")
        choice = input("\nבחירה (1-4): ").strip()

        if choice == "1":
            await post_to_own_channels(app, MY_CHANNELS)

        elif choice == "2":
            await promote_in_groups(app, MY_CHANNELS, TARGET_GROUPS)

        elif choice == "3":
            posts = int(input("כמה פוסטים ביום? [3]: ") or 3)
            hours = int(input("משך קמפיין בשעות? [24]: ") or 24)
            await schedule_campaign(app, MY_CHANNELS, TARGET_GROUPS, posts, hours)

        elif choice == "4":
            await optimize_search_ranking(app, MY_CHANNELS)

        else:
            print("בחירה לא תקינה")

    print("\n✅ הסתיים!")


if __name__ == "__main__":
    asyncio.run(main())
