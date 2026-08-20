"""
main.py -- run this: `python main.py`

A plain terminal chat loop with Jarvis (the orchestrator). Type a message, press enter,
read the reply, repeat. Ctrl+C or type 'exit' to quit.

This file is intentionally tiny -- all the actual logic lives in agent.py, orchestrator.py,
coding_agent.py, and the tools_*.py files. If you're reading this project top-down for the
first time, this is a fine place to start, then go read agent.py next.
"""

import os
import sys

from dotenv import load_dotenv

load_dotenv()  # pulls ANTHROPIC_API_KEY (and JARVIS_MODEL, if set) from .env into the environment

if not os.environ.get("ANTHROPIC_API_KEY"):
    print("No ANTHROPIC_API_KEY found.")
    print("Copy .env.example to .env and paste in a real key from console.anthropic.com, then rerun.")
    sys.exit(1)

from orchestrator import build_orchestrator  # noqa: E402  (import after the key check on purpose)

# Deliberately NOT the same file telegram_bot.py uses. main.py is for local testing --
# poking at Jarvis by hand, trying things out -- and shouldn't read from or write to the
# one real ongoing conversation you have with Jarvis day to day over Telegram. Two
# processes sharing one memory file with no locking would race and silently clobber each
# other's saved turns; giving each its own file sidesteps that entirely.
LOCAL_TEST_MEMORY_PATH = "memory/local_test_history.json"


def main():
    jarvis = build_orchestrator(memory_path=LOCAL_TEST_MEMORY_PATH)

    prior_turns = sum(1 for m in jarvis.history if m["role"] == "user" and isinstance(m["content"], str))
    if prior_turns:
        print(f"Jarvis (local test mode) is up -- {prior_turns} earlier local-test message(s) remembered.")
        print("This is a separate scratch conversation from the real one on Telegram.")
        print("Type a message ('exit' to quit, 'forget' to wipe local-test memory).\n")
    else:
        print("Jarvis (local test mode) is up. This is a separate scratch conversation from Telegram.")
        print("Type a message (or 'exit' to quit).\n")

    while True:
        try:
            user_input = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nbye.")
            break

        if not user_input:
            continue
        if user_input.lower() in {"exit", "quit"}:
            print("bye.")
            break
        if user_input.lower() == "forget":
            jarvis.forget()
            print("\njarvis> Memory wiped -- starting fresh from here.\n")
            continue

        reply = jarvis.run(user_input)
        print(f"\njarvis> {reply}\n")


if __name__ == "__main__":
    main()
