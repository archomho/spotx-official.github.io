"""Fetch and parse RSS feeds, return new articles."""
import feedparser
import storage


def fetch_new_articles(max_per_feed: int = 5) -> list[dict]:
    """Return list of {title, url, summary, source} for unseen articles."""
    feeds = storage.get_feeds()
    articles = []

    for feed_url in feeds:
        try:
            parsed = feedparser.parse(feed_url)
            feed_title = parsed.feed.get("title", feed_url)

            for entry in parsed.entries[:max_per_feed]:
                url = entry.get("link", "")
                if not url or storage.is_seen(url):
                    continue

                summary = entry.get("summary", "")
                # נקה HTML בסיסי
                summary = _strip_html(summary)
                if len(summary) > 300:
                    summary = summary[:297] + "..."

                articles.append({
                    "title": entry.get("title", "ללא כותרת"),
                    "url": url,
                    "summary": summary,
                    "source": feed_title,
                })
        except Exception:
            pass

    return articles


def _strip_html(text: str) -> str:
    import re
    return re.sub(r"<[^>]+>", "", text).strip()
