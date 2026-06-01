#!/usr/bin/env python3
"""Telegram broadcast bot.

A small command-line tool that publishes a message to all of *your own*
private Telegram groups at once.

Subcommands
-----------
  discover    Listen for groups the bot was added to and save their chat IDs.
  list        Show the groups currently saved in groups.json.
  broadcast   Send a message to every saved group.

Setup
-----
  1. Create a bot with @BotFather and copy the token.
  2. export TELEGRAM_BOT_TOKEN="123456:ABC-DEF..."
  3. Add the bot to each of your private groups (make it admin so it can post).
  4. python bot.py discover      # then write something in each group
  5. python bot.py broadcast -m "Hello everyone!"
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import requests

API_BASE = "https://api.telegram.org/bot{token}/{method}"
GROUPS_FILE = Path(__file__).resolve().parent / "groups.json"


def get_token() -> str:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        sys.exit(
            "Error: TELEGRAM_BOT_TOKEN is not set.\n"
            'Run: export TELEGRAM_BOT_TOKEN="<token from @BotFather>"'
        )
    return token


def api_call(token: str, method: str, **params):
    """Call a Telegram Bot API method and return the parsed 'result'."""
    url = API_BASE.format(token=token, method=method)
    resp = requests.post(url, data=params, timeout=30)
    payload = resp.json()
    if not payload.get("ok"):
        raise RuntimeError(
            f"Telegram API error on {method}: "
            f"{payload.get('error_code')} {payload.get('description')}"
        )
    return payload["result"]


def load_groups() -> dict[str, dict]:
    if GROUPS_FILE.exists():
        return json.loads(GROUPS_FILE.read_text(encoding="utf-8"))
    return {}


def save_groups(groups: dict[str, dict]) -> None:
    GROUPS_FILE.write_text(
        json.dumps(groups, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


# --------------------------------------------------------------------------- #
# Subcommands
# --------------------------------------------------------------------------- #
def cmd_discover(args) -> None:
    """Poll getUpdates and record every group/supergroup the bot can see."""
    token = get_token()
    groups = load_groups()
    print(
        "Listening for group activity... Add the bot to your groups and send a "
        "message in each.\nPress Ctrl+C to stop.\n"
    )

    offset = None
    deadline = time.time() + args.seconds
    try:
        while time.time() < deadline:
            updates = api_call(
                token, "getUpdates", offset=offset, timeout=20,
                allowed_updates=json.dumps(["message", "my_chat_member"]),
            )
            for upd in updates:
                offset = upd["update_id"] + 1
                chat = _chat_from_update(upd)
                if chat and chat["type"] in ("group", "supergroup"):
                    cid = str(chat["id"])
                    title = chat.get("title", "(no title)")
                    if cid not in groups:
                        print(f"  + found group: {title} ({cid})")
                    groups[cid] = {"title": title, "type": chat["type"]}
                    save_groups(groups)
    except KeyboardInterrupt:
        pass

    print(f"\nSaved {len(groups)} group(s) to {GROUPS_FILE.name}.")


def _chat_from_update(upd: dict) -> dict | None:
    if "message" in upd:
        return upd["message"].get("chat")
    if "my_chat_member" in upd:
        return upd["my_chat_member"].get("chat")
    return None


def cmd_list(args) -> None:
    groups = load_groups()
    if not groups:
        print("No groups saved yet. Run: python bot.py discover")
        return
    print(f"{len(groups)} saved group(s):")
    for cid, info in groups.items():
        print(f"  {cid}  {info.get('title', '')}")


def cmd_broadcast(args) -> None:
    token = get_token()
    groups = load_groups()
    if not groups:
        sys.exit("No groups saved. Run 'discover' first.")

    text = args.message
    if args.file:
        text = Path(args.file).read_text(encoding="utf-8")
    if not text:
        sys.exit("Provide a message with -m/--message or -f/--file.")

    sent, failed = 0, 0
    for cid, info in groups.items():
        try:
            api_call(
                token, "sendMessage", chat_id=cid, text=text,
                parse_mode=args.parse_mode, disable_web_page_preview=True,
            )
            sent += 1
            print(f"  ✓ sent to {info.get('title', cid)}")
        except RuntimeError as exc:
            failed += 1
            print(f"  ✗ failed for {info.get('title', cid)}: {exc}")
        time.sleep(args.delay)  # stay within Telegram rate limits

    print(f"\nDone. Sent: {sent}, failed: {failed}.")


# --------------------------------------------------------------------------- #
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_disc = sub.add_parser("discover", help="find and save group chat IDs")
    p_disc.add_argument(
        "-s", "--seconds", type=int, default=120,
        help="how long to listen for groups (default: 120)",
    )
    p_disc.set_defaults(func=cmd_discover)

    p_list = sub.add_parser("list", help="show saved groups")
    p_list.set_defaults(func=cmd_list)

    p_bc = sub.add_parser("broadcast", help="send a message to all saved groups")
    p_bc.add_argument("-m", "--message", help="message text")
    p_bc.add_argument("-f", "--file", help="read message text from a file")
    p_bc.add_argument(
        "--parse-mode", default="HTML", choices=["HTML", "MarkdownV2", ""],
        help="Telegram formatting mode (default: HTML)",
    )
    p_bc.add_argument(
        "--delay", type=float, default=0.5,
        help="seconds to wait between messages (default: 0.5)",
    )
    p_bc.set_defaults(func=cmd_broadcast)

    return parser


def main() -> None:
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
