# Jarvis (v0) — orchestrator + coding subagent

A minimal, real multi-agent system: one orchestrator agent ("Jarvis") that talks to you,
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
orchestrator.py        # Jarvis's system prompt + its one tool (delegate to coding agent)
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

Jarvis (the orchestrator) now remembers your conversation across runs — every message is
saved to `memory/jarvis_history.json` as it happens, and loaded back in the next time you
run `python main.py`. This is deliberately the simplest thing that works: the whole raw
conversation, saved to a plain JSON file, no database. The subagent's memory (the coding
agent) still resets each run — it's rebuilt fresh inside `delegate_to_coding_agent` every
time you launch Jarvis, on purpose, since it doesn't need to remember past sessions the way
Jarvis does.

Type `forget` at the `you>` prompt to wipe memory and start clean.

Known limitation: nothing trims this file, so the more you talk to Jarvis across runs, the
bigger `memory/jarvis_history.json` gets, and the whole thing gets resent to the API on
every single message — meaning both cost and latency grow the longer the conversation gets.
`forget` is the manual escape hatch for now. The real fix is either a sliding window (only
resend the last N turns) or periodic summarization (compress old turns into a short summary
instead of keeping the raw transcript) — worth doing once this actually becomes annoying,
not before.

## Known limitations of this version (on purpose, for now)

- Only one subagent (coding). More agents = one more `tools_*.py` + `*_agent.py` pair each.
- Terminal-only — no phone/multi-device access yet. That's a real next step (a Telegram
  bot is the fastest way to get "message it from anywhere" without standing up a website),
  but it's a separate layer on top of this engine, not a rewrite of it.
- No sandboxed code *execution* — the coding agent can write files but not run them. Adding
  a `run_python` tool is straightforward but needs real thought about what it's allowed to do.
