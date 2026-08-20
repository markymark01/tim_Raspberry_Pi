"""
tools_coding.py -- tools the coding subagent is allowed to use, sandboxed to workspace/.
"""

import os

WORKSPACE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "workspace")


def _safe_path(relative_path):
    full = os.path.abspath(os.path.join(WORKSPACE_DIR, relative_path))
    if not full.startswith(os.path.abspath(WORKSPACE_DIR) + os.sep) and full != os.path.abspath(WORKSPACE_DIR):
        raise ValueError(f"Path '{relative_path}' escapes the workspace sandbox -- refusing.")
    return full


def read_file(path):
    full = _safe_path(path)
    if not os.path.exists(full):
        return f"Error: {path} does not exist in the workspace."
    with open(full, "r") as f:
        return f.read()


def write_file(path, content):
    full = _safe_path(path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w") as f:
        f.write(content)
    return f"Wrote {len(content)} characters to {path}."


def list_files(path="."):
    full = _safe_path(path)
    if not os.path.exists(full):
        return f"Error: {path} does not exist in the workspace."
    entries = sorted(os.listdir(full))
    return "\n".join(entries) if entries else "(empty directory)"


CODING_TOOLS = [
    {
        "name": "read_file",
        "description": "Read the full contents of a text file inside the project workspace.",
        "input_schema": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Path relative to the workspace root."}},
            "required": ["path"],
        },
    },
    {
        "name": "write_file",
        "description": "Create or overwrite a text file inside the project workspace. Always write the FULL file contents.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Path relative to the workspace root."},
                "content": {"type": "string", "description": "The complete contents to write."},
            },
            "required": ["path", "content"],
        },
    },
    {
        "name": "list_files",
        "description": "List files/folders at a given path inside the project workspace.",
        "input_schema": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Path relative to the workspace root. Defaults to root."}},
            "required": [],
        },
    },
]

CODING_TOOL_IMPLS = {
    "read_file": read_file,
    "write_file": write_file,
    "list_files": list_files,
}
