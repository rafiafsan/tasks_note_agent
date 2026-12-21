"""The tools the LLM may use, their schemas, and a safe way to run them."""
import json
from datetime import datetime

import config
import storage


def add_task(title: str):
    """Save a new task or note."""
    if not isinstance(title, str) or not title.strip():
        return {"ok": False, "error": "Task title cannot be empty."}
    title = title.strip()
    if len(title) > config.MAX_TITLE_LENGTH:
        return {"ok": False,
                "error": f"Task title is longer than {config.MAX_TITLE_LENGTH} characters."}

    tasks = storage.load_tasks()
    task = {"id": len(tasks) + 1, "title": title,
            "created_at": datetime.now().isoformat(timespec="seconds")}
    tasks.append(task)
    storage.save_tasks(tasks)
    return {"ok": True, "message": "Task saved.", "task": task}


def list_tasks():
    """Return every saved task."""
    tasks = storage.load_tasks()
    if not tasks:
        return {"ok": True, "tasks": [], "message": "There are no tasks yet."}
    return {"ok": True, "tasks": tasks}


# Only functions listed here can ever run. The LLM cannot execute other code.
AVAILABLE_TOOLS = {"add_task": add_task, "list_tasks": list_tasks}

# Descriptions of the tools, in OpenAI's function calling format.
TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "add_task",
            "description": "Save one new task, note or reminder.",
            "parameters": {
                "type": "object",
                "properties": {
                    "title": {"type": "string",
                              "description": "Short task text, including any time mentioned."},
                },
                "required": ["title"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_tasks",
            "description": "Get all saved tasks and notes.",
            "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
        },
    },
]


def execute_tool(name, raw_arguments):
    """Run a tool requested by the LLM.

    Always returns a dictionary and never raises, so the agent loop cannot crash.
    """
    if name not in AVAILABLE_TOOLS:
        return {"ok": False, "error": f"Unknown tool: {name}"}
    try:
        arguments = json.loads(raw_arguments or "{}")
        if not isinstance(arguments, dict):
            return {"ok": False, "error": "Arguments must be a JSON object."}
        return AVAILABLE_TOOLS[name](**arguments)
    except json.JSONDecodeError:
        return {"ok": False, "error": "Arguments were not valid JSON."}
    except TypeError as error:  # missing or unexpected argument
        return {"ok": False, "error": f"Invalid arguments: {error}"}
    except storage.StorageError as error:
        return {"ok": False, "error": str(error)}
