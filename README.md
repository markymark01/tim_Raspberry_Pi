# Tim (v0) — orchestrator + coding subagent

A minimal, real multi-agent system: one orchestrator agent ("Tim") that talks to you,
and one specialist subagent that can read/write files when you ask for coding help.
Everything is hand-rolled on the raw Anthropic API (no framework) on purpose — the point of
v0 is to see exactly how the machinery works before adopting anything higher-level.

## Setup

```bash
python3 -m venv venv
source venv/bin/activate          # on Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env              # then paste a real key from console.anthropic.com into .env
python main.py
```

Get a key: console.anthropic.com -> API Keys -> Create Key. This is separate from your
Claude.ai/Claude app login, and billing is pay-per-token, not your Claude subscription.
Add a small amount of credit before testing (a few dollars covers a lot of experimentation).

## How it's organized

```
main.py               # the terminal chat loop you actually run
orchestrator.py        # Tim's system prompt + its one tool (delegate to coding agent)
coding_agent.py         # the coding subagent's system prompt
agent.py                # the generic loop every agent (orchestrator or subagent) runs on
tools_orchestrator.py   # schema + implementation for delegate_to_coding_agent
tools_coding.py          # schema + implementations for read_file / write_file / list_files
workspace/                # sandbox directory -- the coding agent can only touch files in here
```

Start reading at `main.py`, then `agent.py` -- everything else is just a system prompt and a
toolset plugged into that same loop.

## Try it

```
you> what's 2+2
you> write a python script in workspace/ that reverses a string from stdin, then run me
     through what it does
you> list what's in the workspace right now
```

The first one won't touch the coding agent at all (no delegation needed). The second one
will — watch the terminal print `[orchestrator] delegating to coding-agent: ...` and then
`[coding-agent] calling tool(s): write_file`.

## Memory

Tim (the orchestrator) now remembers your conversation across runs — every message is
saved to `memory/Tim_history.json` as it happens, and loaded back in the next time you
run `python main.py`. This is deliberately the simplest thing that works: the whole raw
conversation, saved to a plain JSON file, no database. The subagent's memory (the coding
agent) still resets each run — it's rebuilt fresh inside `delegate_to_coding_agent` every
time you launch Tim, on purpose, since it doesn't need to remember past sessions the way
Tim does.

Type `forget` at the `you>` prompt to wipe memory and start clean.

Known limitation: nothing trims this file, so the more you talk to Tim across runs, the
bigger `memory/Tim_history.json` gets, and the whole thing gets resent to the API on
every single message — meaning both cost and latency grow the longer the conversation gets.
`forget` is the manual escape hatch for now. The real fix is either a sliding window (only
resend the last N turns) or periodic summarization (compress old turns into a short summary
instead of keeping the raw transcript) — worth doing once this actually becomes annoying,
not before.

## Deployed on Tim (the Pi)

This isn't just running on a laptop anymore — it lives on a Raspberry Pi (named Tim),
always on, no terminal required:

- **`telegram_bot.py`** is the real, always-on way to talk to Tim now — message it from
  your phone from anywhere, not just a terminal. It calls the exact same
  `build_orchestrator()` / `Tim.run(text)` as `main.py` underneath; only the "front door"
  changed. `main.py` still works and is useful, but it's for local testing now — it writes to
  its own separate memory file so it can never collide with the Telegram bot's real
  conversation history.
- All three of the always-on pieces (`telegram_bot.py`, `status_server.py`, and
  `oled_status.py`) run as **systemd services** — they start automatically on boot and
  restart themselves if they crash, with zero manual steps. Confirmed with an actual
  `sudo reboot` on Tim: everything came back on its own.
- **`status_server.py`** serves a live status page (`http://tim.local:8080` on the local
  network) that actually checks `systemctl is-active` for each service in real time —
  it's not a plan you update by hand, it's asking the Pi directly whether things are
  actually running right now.
- **Tailscale** gives private, encrypted access to Tim from anywhere — not just the home
  network. Once your own devices are signed into the same Tailscale account, `tim.local`
  (or `http://tim:8080`) works from cellular data, a coffee shop, wherever, with nothing
  exposed to the public internet the way port-forwarding would be.
- **Pi-hole** is installed and verified working (resolves real DNS queries, dashboard's
  reachable) but not yet pointed at by the router, so it's not filtering the whole network
  yet — that's the last step to flip it on.

## Known limitations of this version (on purpose, for now)

- Only one subagent (coding). More agents = one more `tools_*.py` + `*_agent.py` pair each.
- No sandboxed code *execution* — the coding agent can write files but not run them. Adding
  a `run_python` tool is straightforward but needs real thought about what it's allowed to do.
