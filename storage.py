"""Reading and writing tasks in a local JSON file."""
import json
import os

import config


class StorageError(Exception):
    """Raised when the task file cannot be read or written."""


def load_tasks():
    """Return the list of saved tasks. A missing or empty file means no tasks."""
    try:
        text = config.TASKS_FILE.read_text(encoding="utf-8")
        tasks = json.loads(text) if text.strip() else []
    except FileNotFoundError:
        return []
    except (OSError, ValueError) as error:
        # Stop here, so that a damaged file is never silently overwritten.
        raise StorageError(f"Could not read {config.TASKS_FILE.name}: {error}") from error

    valid = isinstance(tasks, list) and all(
        isinstance(task, dict) and isinstance(task.get("title"), str) for task in tasks)
    if not valid:
        raise StorageError(f"{config.TASKS_FILE.name} does not contain a list of tasks.")
    return tasks


def save_tasks(tasks):
    """Write all tasks. A temporary file protects against half-written data."""
    temp_file = config.TASKS_FILE.with_suffix(".tmp")
    try:
        config.TASKS_FILE.parent.mkdir(parents=True, exist_ok=True)
        temp_file.write_text(json.dumps(tasks, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(temp_file, config.TASKS_FILE)
    except OSError as error:
        raise StorageError(f"Could not save tasks: {error}") from error
