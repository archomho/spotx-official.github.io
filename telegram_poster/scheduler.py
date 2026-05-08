import asyncio
import schedule
import time
import threading
from bot import post_to_all_groups

# ===== תזמון אוטומטי =====
# שנה את השעות לפי הצורך

def run_async(coro):
    asyncio.run(coro)

def schedule_posts():
    # פרסום כל יום בשעות אלו:
    schedule.every().day.at("09:00").do(run_async, post_to_all_groups())
    schedule.every().day.at("14:00").do(run_async, post_to_all_groups())
    schedule.every().day.at("20:00").do(run_async, post_to_all_groups())

    print("🕐 מתזמן פרסום אוטומטי - עצור עם Ctrl+C")

    while True:
        schedule.run_pending()
        time.sleep(60)

if __name__ == "__main__":
    schedule_posts()
