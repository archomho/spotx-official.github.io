"""Persistent JSON storage for groups, feeds, and seen articles."""
import json
import os
from pathlib import Path

DATA_FILE = Path(__file__).parent / "data.json"

_defaults = {
    "groups": [],       # list of chat_id (int) to publish to
    "feeds": [],        # list of RSS feed URLs
    "seen": [],         # list of article URLs already posted
}


def _load() -> dict:
    if DATA_FILE.exists():
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            for key, val in _defaults.items():
                data.setdefault(key, val)
            return data
        except (json.JSONDecodeError, IOError):
            pass
    return dict(_defaults)


def _save(data: dict) -> None:
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# --- groups ---

def get_groups() -> list[int]:
    return _load()["groups"]


def add_group(chat_id: int) -> bool:
    data = _load()
    if chat_id in data["groups"]:
        return False
    data["groups"].append(chat_id)
    _save(data)
    return True


def remove_group(chat_id: int) -> bool:
    data = _load()
    if chat_id not in data["groups"]:
        return False
    data["groups"].remove(chat_id)
    _save(data)
    return True


# --- feeds ---

def get_feeds() -> list[str]:
    return _load()["feeds"]


def add_feed(url: str) -> bool:
    data = _load()
    if url in data["feeds"]:
        return False
    data["feeds"].append(url)
    _save(data)
    return True


def remove_feed(url: str) -> bool:
    data = _load()
    if url not in data["feeds"]:
        return False
    data["feeds"].remove(url)
    _save(data)
    return True


# --- seen articles ---

def is_seen(url: str) -> bool:
    return url in _load()["seen"]


def mark_seen(url: str) -> None:
    data = _load()
    if url not in data["seen"]:
        data["seen"].append(url)
        # שמור רק 1000 האחרונים
        if len(data["seen"]) > 1000:
            data["seen"] = data["seen"][-1000:]
        _save(data)
