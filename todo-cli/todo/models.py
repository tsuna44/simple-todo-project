from dataclasses import dataclass
from datetime import date


@dataclass
class Task:
    id: int
    title: str
    done: bool = False
    due_date: date | None = None

    def is_overdue(self, today: date | None = None) -> bool:
        if self.due_date is None or self.done:
            return False
        return self.due_date < (today or date.today())
