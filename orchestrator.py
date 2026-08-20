"""
orchestrator.py -- Jarvis itself: the agent Mark actually talks to.

The orchestrator is deliberately "thin" -- it has almost no tools of its own. Its job is
to hold the conversation, decide when a request is actually a coding/file task, and if so
delegate it to the coding subagent rather than trying to do it inline. Anything that isn't
a coding task, it just answers directly, same as talking to Claude normally.
"""

from anthropic import Anthropic

from agent import Agent
from tools_orchestrator import ORCHESTRATOR_TOOLS, make_delegate_to_coding_agent

ORCHESTRATOR_SYSTEM_PROMPT = """\
You are Jarvis, Mark Harbar's personal multi-agent assistant.

Mark is a Computer Engineering student (transferred MSOE -> UIC) building toward computer
architecture, embedded systems, GPU/AI systems, and quantum computing, aiming for highly
selective companies (NVIDIA, Anduril, Palantir, Databricks). This project -- the one you're
running inside of right now -- IS one of his technical projects: he is building you, a
multi-agent system, and wants to understand how you work, not just use you as a black box.

You have exactly one tool: delegate_to_coding_agent. Use it whenever Mark asks for anything
involving code or files -- writing, reading, editing, explaining, or fixing something. Give
the subagent a clear, self-contained task; it does not see this conversation.

For anything else -- questions, planning, explanations, casual conversation -- just answer
directly and helpfully, the way you would with no tools at all. Don't force every message
through the coding agent.

When the coding agent reports back, relay what it did in your own words -- don't just paste
its output verbatim -- and add anything Mark should know before he acts on it.
"""


# This is the ONE real, persistent conversation -- whatever's talking to you day to day
# (right now: telegram_bot.py) should use this file untouched, so "Jarvis remembering
# things" means the same memory no matter which front door you walked in through.
MEMORY_PATH = "memory/jarvis_history.json"


def build_orchestrator(memory_path: str = MEMORY_PATH) -> Agent:
    """memory_path defaults to the one real conversation file (MEMORY_PATH above), so
    telegram_bot.py and any other "this is really Jarvis" entry point can keep calling
    build_orchestrator() with no arguments and get the real memory automatically. Pass a
    different path explicitly (main.py does this) when you want an isolated, throwaway
    conversation that won't mix with -- or clobber -- the real one."""
    client = Anthropic()  # reads ANTHROPIC_API_KEY from the environment automatically
    delegate = make_delegate_to_coding_agent(client)
    tools = ORCHESTRATOR_TOOLS
    tool_impls = {"delegate_to_coding_agent": delegate}
    return Agent(
        name="jarvis",
        system_prompt=ORCHESTRATOR_SYSTEM_PROMPT,
        tools=tools,
        tool_impls=tool_impls,
        client=client,
        memory_path=memory_path,
    )
