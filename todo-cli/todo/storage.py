import json
import os
from pathlib import Path
from .models import Task

DEFAULT_STORAGE = Path.home() / ".todo-cli" / "tasks.json"


def _storage_path() -> Path:
    env = os.environ.get("TODO_STORAGE")
    return Path(env) if env else DEFAULT_STORAGE


def load() -> list[Task]:
    p = _storage_path()
    if not p.exists():
        return []
    with p.open() as f:
        return [Task(**item) for item in json.load(f)]


def save(tasks: list[Task]) -> None:
    p = _storage_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w") as f:
        json.dump([vars(t) for t in tasks], f, indent=2, ensure_ascii=False)
