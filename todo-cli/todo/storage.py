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
        # None フィールドを除外して保存する（due_date=None のタスクは due_date キーを JSON に含めない）
        # 条件は `if v is not None`（`if v` ではない）：done=False や title="" 等の falsy 値は除外しない
        json.dump(
            [{k: v for k, v in vars(t).items() if v is not None} for t in tasks],
            f,
            indent=2,
            ensure_ascii=False,
        )
