"""
telegram_bot.py -- run this INSTEAD OF main.py to talk to Jarvis from your phone/laptop
via Telegram, instead of a terminal.

This file changes NOTHING about how Jarvis thinks. main.py's "front door" is your terminal
(stdin/stdout). This one's front door is Telegram's servers. Both call the exact same
build_orchestrator() and jarvis.run(text) underneath -- that's the payoff of keeping "the
agent" (agent.py, orchestrator.py, coding_agent.py) separate from "the interface": swapping
how you reach Jarvis never requires touching how Jarvis thinks.

Mechanically:
  1. Telegram's Bot API is a plain HTTPS + JSON API -- no special library needed, just requests.
  2. This script asks Telegram, in a loop, "any new messages for my bot?" (long polling via
     getUpdates). Telegram holds the connection open up to 30s and replies as soon as something
     arrives -- so this isn't hammering their servers, it's an efficient wait.
  3. Each new message, if it's from YOUR Telegram account (checked against
     TELEGRAM_ALLOWED_CHAT_ID, not just anyone who finds the bot's username), gets handed to
     jarvis.run(text) -- identical to typing into main.py's terminal prompt.
  4. Jarvis's reply gets POSTed to Telegram's sendMessage endpoint, which delivers it to
     your phone or laptop's Telegram app.

Security: without the chat-ID check, anyone who found this bot's username could message it
and burn your API credits, or worse, get the coding agent writing files. Never remove that check.
"""

import os
import time

import requests
from dotenv import load_dotenv

from orchestrator import build_orchestrator

load_dotenv()

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
ALLOWED_CHAT_ID = os.environ.get("TELEGRAM_ALLOWED_CHAT_ID")

if not BOT_TOKEN:
    raise SystemExit("No TELEGRAM_BOT_TOKEN in .env -- get one from @BotFather on Telegram first.")
if not ALLOWED_CHAT_ID:
    raise SystemExit("No TELEGRAM_ALLOWED_CHAT_ID in .env -- get your ID from @userinfobot on Telegram first.")

API_BASE = f"https://api.telegram.org/bot{BOT_TOKEN}"


def get_updates(offset):
    resp = requests.get(f"{API_BASE}/getUpdates", params={"offset": offset, "timeout": 30}, timeout=35)
    resp.raise_for_status()
    return resp.json()["result"]


def send_message(chat_id, text):
    # Telegram caps messages at 4096 characters -- split if Jarvis writes something long.
    for i in range(0, len(text), 4000):
        resp = requests.post(f"{API_BASE}/sendMessage", data={"chat_id": chat_id, "text": text[i:i + 4000]})
        if not resp.ok:
            # Don't fail silently -- print exactly what Telegram rejected and why.
            print(f"  [telegram] sendMessage FAILED ({resp.status_code}): {resp.text}")


def main():
    print("Telegram bot starting. Building Jarvis...")
    jarvis = build_orchestrator()  # no memory_path override -> uses the real memory/jarvis_history.json
    print(f"Listening for messages from chat ID {ALLOWED_CHAT_ID}...")

    offset = 0
    while True:
        try:
            updates = get_updates(offset)
        except requests.exceptions.RequestException as exc:
            print(f"Network hiccup talking to Telegram: {exc}. Retrying in 5s.")
            time.sleep(5)
            continue

        for update in updates:
            offset = update["update_id"] + 1

            message = update.get("message")
            if not message or "text" not in message:
                continue  # not plain text (photo, sticker, etc.) -- ignore

            chat_id = str(message["chat"]["id"])
            text = message["text"]

            if chat_id != ALLOWED_CHAT_ID:
                print(f"Ignoring message from unauthorized chat ID {chat_id}")
                continue

            print(f"you (telegram)> {text}")
            reply = jarvis.run(text)
            print(f"jarvis> {reply}")
            send_message(chat_id, reply)


if __name__ == "__main__":
    main()
