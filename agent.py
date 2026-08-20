"""
agent.py -- the one piece of machinery every agent in this project is built from.

This is the core idea of "an AI agent": it is NOT magic. It's a loop.

    1. You send Claude the conversation so far, plus a list of tools it's allowed to use.
    2. Claude replies. Its reply is a list of content blocks -- some are just text,
       some are "tool_use" blocks, which mean "I want to call this Python function
       with these arguments."
    3. If there are tool_use blocks, YOU (this code) actually run those Python
       functions -- Claude cannot execute code itself, it can only ask you to.
    4. You feed the function's return value back to Claude as a "tool_result" block,
       appended to the conversation.
    5. Repeat from step 1. Claude sees the result and decides what to do next --
       call another tool, or just answer in plain text.
    6. When Claude's reply has no tool_use blocks left, the loop ends -- that's the
       agent's final answer for this turn.

Every "agent" in this project (the orchestrator, the coding subagent, and any you
add later) is just: a system prompt (its personality/instructions) + a list of tools
(Python functions it's allowed to call) + this loop. That's the whole pattern behind
"multi-agent systems" -- there's no separate deep magic per agent, just different
prompts and different toolsets wired into the same loop.
"""

import json
import os
from pathlib import Path

from anthropic import Anthropic

MODEL = os.environ.get("JARVIS_MODEL", "claude-sonnet-4-5-20250929")
MAX_TOKENS = 4096


class Agent:
    """A single Claude-powered agent: a system prompt + a set of tools + conversation memory."""

    def __init__(
        self,
        name: str,
        system_prompt: str,
        tools: list[dict],
        tool_impls: dict,
        client: Anthropic | None = None,
        memory_path: str | None = None,
    ):
        """
        name: just for logging, so you can see which agent is "speaking" in the terminal.
        system_prompt: this agent's instructions/personality. This is where you tell an
            agent who it is and how to behave -- it's the main lever you have over an agent's
            behavior, more than the tools themselves.
        tools: a list of tool schemas in Anthropic's format -- see tools_coding.py or
            tools_orchestrator.py for real examples. This tells Claude what functions
            exist and what arguments each one takes (Claude reads these schemas to decide
            when and how to call a tool).
        tool_impls: a dict mapping a tool's name (a string) to the actual Python function
            that implements it. When Claude asks to call "read_file", we look up
            tool_impls["read_file"] and call it with the arguments Claude provided.
        client: the Anthropic API client. Subagents share the orchestrator's client so we
            don't reconnect for every call.
        memory_path: if given, this agent's conversation history is loaded from this JSON
            file on startup (if it exists) and re-saved to it after every turn, so the
            agent remembers earlier turns across separate `python main.py` runs, not just
            within one run. Leave as None for an agent that should only remember things
            within a single run (e.g. a subagent that's rebuilt fresh each time).
        """
        self.name = name
        self.system_prompt = system_prompt
        self.tools = tools
        self.tool_impls = tool_impls
        self.client = client or Anthropic()
        self.memory_path = Path(memory_path) if memory_path else None
        self.history: list[dict] = self._load_history()  # the running conversation, Claude's format

    def _load_history(self) -> list[dict]:
        """Read this agent's saved conversation back off disk, if it has one. Every
        message we store is a plain dict (see _serialize_block below), so this is just
        JSON -- nothing Claude-SDK-specific to reconstruct."""
        if self.memory_path and self.memory_path.exists():
            try:
                return json.loads(self.memory_path.read_text())
            except (json.JSONDecodeError, OSError) as exc:
                print(f"  [{self.name}] couldn't load memory from {self.memory_path} ({exc}) -- starting fresh")
        return []

    def _save_history(self) -> None:
        """Write the current conversation to disk. Called after every message we add,
        not just at the end of run(), so a crash or a Pi losing power mid-conversation
        loses at most the in-flight API call, not everything said before it."""
        if not self.memory_path:
            return
        self.memory_path.parent.mkdir(parents=True, exist_ok=True)
        self.memory_path.write_text(json.dumps(self.history, indent=2))

    def _append(self, role: str, content) -> None:
        """Add a turn to history and immediately persist it (if this agent has memory)."""
        self.history.append({"role": role, "content": content})
        self._save_history()

    def forget(self) -> None:
        """Wipe this agent's memory, in RAM and on disk. Used by main.py's 'forget' command."""
        self.history = []
        if self.memory_path and self.memory_path.exists():
            self.memory_path.unlink()

    @staticmethod
    def _serialize_block(block) -> dict:
        """Claude's SDK gives us response.content as a list of typed objects (TextBlock,
        ToolUseBlock, ...), not plain dicts. We convert every block to a plain dict the
        moment we receive it, so self.history is ALWAYS json.dumps-able -- that's what
        makes saving it to disk a one-liner instead of a custom serializer."""
        if isinstance(block, dict):
            return block
        return block.model_dump()

    def run(self, user_message: str) -> str:
        """Send a new user message, run the tool loop until Claude stops calling tools,
        and return its final text answer. This also mutates self.history (and, if this
        agent has a memory_path, saves it to disk after every turn), so the agent
        remembers earlier turns -- across runs, not just within one run."""
        self._append("user", user_message)

        while True:
            response = self.client.messages.create(
                model=MODEL,
                max_tokens=MAX_TOKENS,
                system=self.system_prompt,
                tools=self.tools,
                messages=self.history,
            )

            # Claude's reply becomes part of the conversation regardless of what's in it.
            assistant_content = [self._serialize_block(b) for b in response.content]
            self._append("assistant", assistant_content)

            tool_use_blocks = [b for b in assistant_content if b["type"] == "tool_use"]

            if not tool_use_blocks:
                # No tool calls in this reply -> Claude is done, this is its final answer.
                text_blocks = [b["text"] for b in assistant_content if b["type"] == "text"]
                return "\n".join(text_blocks).strip()

            # Claude wants to call one or more tools. Run each one for real, then hand
            # the results back so Claude can see what happened and decide what's next.
            print(f"  [{self.name}] calling tool(s): {', '.join(b['name'] for b in tool_use_blocks)}")
            tool_results = []
            for block in tool_use_blocks:
                impl = self.tool_impls.get(block["name"])
                if impl is None:
                    result_text = f"Error: no implementation registered for tool '{block['name']}'"
                else:
                    try:
                        result_text = impl(**block["input"])
                    except Exception as exc:  # a tool failing shouldn't crash the whole agent
                        result_text = f"Error running tool '{block['name']}': {exc}"

                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block["id"],
                    "content": str(result_text),
                })

            # Tool results go back as a "user" turn -- that's just the API's convention
            # for "here's data from outside the model, not something the human typed."
            self._append("user", tool_results)
            # Loop back to the top: Claude sees the tool results and replies again.
