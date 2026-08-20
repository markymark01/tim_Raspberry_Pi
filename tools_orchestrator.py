"""
tools_orchestrator.py -- the orchestrator's only tool: delegating to the coding subagent.
"""

from coding_agent import build_coding_agent


def make_delegate_to_coding_agent(client):
    coding_agent = build_coding_agent(client=client)

    def delegate_to_coding_agent(task):
        print(f"  [orchestrator] delegating to coding-agent: {task[:80]}...")
        return coding_agent.run(task)

    return delegate_to_coding_agent


ORCHESTRATOR_TOOLS = [
    {
        "name": "delegate_to_coding_agent",
        "description": "Hand a coding or file-editing task to the specialist coding subagent, which can "
                        "read and write files in the project workspace. Use this any time Mark asks you to "
                        "write, read, fix, or explain code, or to create/edit a file. Give it a clear, "
                        "self-contained task description -- it does not see this conversation.",
        "input_schema": {
            "type": "object",
            "properties": {
                "task": {"type": "string", "description": "A clear, complete description of the coding task."},
            },
            "required": ["task"],
        },
    },
]
