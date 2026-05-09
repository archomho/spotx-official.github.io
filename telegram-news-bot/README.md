# Telegram News Bot 📰

בוט טלגרם שמפרסם חדשות מפידי RSS לקבוצות שלך אוטומטית.

## התקנה

```bash
cd telegram-news-bot
pip install -r requirements.txt
cp .env.example .env
```

ערוך את קובץ `.env`:
```
BOT_TOKEN=הטוקן_מ_BotFather
ADMIN_ID=מזהה_המשתמש_שלך
FETCH_INTERVAL_HOURS=6
```

### איך מקבלים את הטוקן?
1. פתח שיחה עם [@BotFather](https://t.me/BotFather) בטלגרם
2. שלח `/newbot` ועקוב אחרי ההוראות
3. קבל את ה-Token והדבק ב-.env

### איך מוצאים את ה-ADMIN_ID?
1. שלח הודעה ל-[@userinfobot](https://t.me/userinfobot)
2. קבל את ה-ID שלך

## הרצה

```bash
python bot.py
```

## פקודות הבוט

| פקודה | תיאור |
|-------|--------|
| `/start` | הצג עזרה |
| `/addgroup` | הוסף את הצ'אט הנוכחי לרשימת הפרסום |
| `/addgroup -100123456789` | הוסף קבוצה לפי מזהה |
| `/removegroup` | הסר קבוצה (תפריט) |
| `/listgroups` | הצג את כל הקבוצות הרשומות |
| `/addfeed <url>` | הוסף פיד RSS |
| `/removefeed` | הסר פיד (תפריט) |
| `/listfeeds` | הצג את כל הפידים |
| `/fetchnow` | שלוף ופרסם חדשות עכשיו |
| `/postnews <טקסט>` | פרסם הודעה ידנית לכל הקבוצות |
| `/status` | הצג מצב הבוט |

## הוספת קבוצה

1. הוסף את הבוט לקבוצה שלך כ-**מנהל**
2. בקבוצה, שלח `/addgroup`  
   — או —  
   שלח `/addgroup -100XXXXXXXXX` עם מזהה הקבוצה

## דוגמאות פידים RSS

```
https://www.ynet.co.il/Integration/StoryRss2.xml
https://rss.haaretz.co.il/rss/RssFeedTechnology.aspx
https://feeds.bbci.co.uk/news/rss.xml
https://techcrunch.com/feed/
```

## הרצה עם systemd (שרת לינוקס)

```ini
[Unit]
Description=Telegram News Bot
After=network.target

[Service]
WorkingDirectory=/path/to/telegram-news-bot
ExecStart=/usr/bin/python3 bot.py
Restart=always

[Install]
WantedBy=multi-user.target
```

## מבנה הפרויקט

```
telegram-news-bot/
├── bot.py          # הבוט הראשי
├── fetcher.py      # שליפת מאמרים מ-RSS
├── storage.py      # שמירת נתונים (JSON)
├── data.json       # נוצר אוטומטית בהרצה ראשונה
├── requirements.txt
├── .env            # הגדרות (לא מועלה ל-git)
└── .env.example    # תבנית
```
