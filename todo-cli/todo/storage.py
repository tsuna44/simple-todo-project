import json
import os
from datetime import date
from pathlib import Path
from .models import Task

DEFAULT_STORAGE = Path.home() / ".todo-cli" / "tasks.json"


def _storage_path() -> Path:
    env = os.environ.get("TODO_STORAGE")
    return Path(env) if env else DEFAULT_STORAGE


def _task_to_dict(task: Task) -> dict:
    return {
        "id": task.id,
        "title": task.title,
        "done": task.done,
        "due_date": task.due_date.isoformat() if task.due_date else None,
    }


def _dict_to_task(data: dict) -> Task:
    raw = data.get("due_date")
    due_date = date.fromisoformat(raw) if raw else None
    return Task(id=data["id"], title=data["title"], done=data["done"], due_date=due_date)


def load() -> list[Task]:
    p = _storage_path()
    if not p.exists():
        return []
    with p.open() as f:
        return [_dict_to_task(item) for item in json.load(f)]


def save(tasks: list[Task]) -> None:
    p = _storage_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w") as f:
        json.dump([_task_to_dict(t) for t in tasks], f, indent=2, ensure_ascii=False)
