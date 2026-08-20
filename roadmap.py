#!/usr/bin/env python3
"""
roadmap.py -- terminal version of pi_roadmap.html.

Same data, no browser needed. Run it bare to see everything, or pass a
status to filter:

    python3 roadmap.py            # show everything
    python3 roadmap.py done       # only done
    python3 roadmap.py progress   # only in-progress
    python3 roadmap.py planned    # only planned
    python3 roadmap.py idea       # only ideas

Alias it (see bottom of this file / the README note) so it's just one word
from anywhere, e.g. `roadmap`.
"""

import sys

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"

COLORS = {
    "done": "\033[92m",       # green
    "progress": "\033[93m",   # yellow
    "planned": "\033[94m",    # blue
    "idea": "\033[95m",       # magenta
}
LABELS = {
    "done": "DONE",
    "progress": "IN PROGRESS",
    "planned": "PLANNED",
    "idea": "IDEA",
}

ITEMS = [
    ("Core system", [
        ("Orchestrator + coding subagent", "done",
         "Jarvis talks to you and delegates coding/file tasks to a specialist "
         "subagent. Hand-rolled on the raw Anthropic API, no framework."),
        ("Persistent memory", "done",
         "Jarvis now saves every message to memory/jarvis_history.json and reloads it "
         "next run. Type 'forget' at the prompt to wipe it. Grows unbounded for now -- "
         "a sliding window or summarization is the natural next step."),
        ("More subagents", "idea",
         "Each new specialist is one more tools_*.py + *_agent.py pair, "
         "same recipe as coding_agent.py. Candidates: research, task-tracker."),
        ("Sandboxed code execution", "idea",
         "Coding agent can write files but not run them. A run_python tool "
         "is easy mechanically, needs real thought on what it's allowed to do."),
    ]),
    ("Pi infrastructure", [
        ("systemd service", "planned",
         "Keep Jarvis running on the Pi without a terminal open, and restart "
         "it automatically if it crashes."),
        ("Pi-hole", "planned",
         "Network-wide ad/tracker blocking for every device via DNS. Tiny "
         "footprint, runs fine alongside Jarvis. Note: if the Pi goes down, "
         "the whole network's DNS goes with it until it's fixed."),
    ]),
    ("Access", [
        ("Telegram bot", "idea",
         "Fastest way to message Jarvis from anywhere without standing up "
         "a full website."),
    ]),
]


def main():
    status_filter = sys.argv[1].lower() if len(sys.argv) > 1 else None
    if status_filter and status_filter not in COLORS:
        print(f"Unknown status '{status_filter}'. Use one of: done, progress, planned, idea")
        sys.exit(1)

    print(f"\n{BOLD}Mark's Pi Roadmap{RESET}")
    if status_filter:
        print(f"{DIM}(showing only: {LABELS[status_filter]}){RESET}")
    print()

    for group_name, items in ITEMS:
        visible = [i for i in items if not status_filter or i[1] == status_filter]
        if not visible:
            continue
        print(f"{BOLD}{group_name}{RESET}")
        for title, status, notes in visible:
            color = COLORS[status]
            label = LABELS[status]
            print(f"  {color}●{RESET} {BOLD}{title}{RESET}  {color}[{label}]{RESET}")
            print(f"    {DIM}{notes}{RESET}")
        print()


if __name__ == "__main__":
    main()
