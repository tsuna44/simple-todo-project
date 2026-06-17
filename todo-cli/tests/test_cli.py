import pytest
from click.testing import CliRunner
from datetime import date
from todo.cli import cli
from todo.models import Task

# ---------------------------------------------------------------------------
# Task.due_date / Task.is_overdue() — Domain Layer unit tests (Task 1)
# ---------------------------------------------------------------------------


class TestTaskDueDateField:
    """due_date フィールドが存在しデフォルト None であることを確認する (REQ 1.1, 1.4)"""

    def test_due_date_field_defaults_to_none(self):
        task = Task(id=1, title="X")
        assert task.due_date is None

    def test_due_date_field_accepts_date_value(self):
        d = date(2026, 6, 30)
        task = Task(id=1, title="X", due_date=d)
        assert task.due_date == d


class TestTaskIsOverdue:
    """is_overdue() の境界条件テスト (REQ 3.1, 3.2, 3.3, 2.1, 2.2, 2.3)"""

    def test_is_overdue_returns_true_when_past_due_and_not_done(self):
        """期限が過去かつ未完了 → True (REQ 3.1)"""
        task = Task(id=1, title="X", due_date=date(2026, 6, 15))
        assert task.is_overdue(today=date(2026, 6, 18)) is True

    def test_is_overdue_returns_false_when_done(self):
        """完了済みタスクは期限が過去でも False (REQ 3.3)"""
        task = Task(id=1, title="X", done=True, due_date=date(2026, 6, 15))
        assert task.is_overdue(today=date(2026, 6, 18)) is False

    def test_is_overdue_returns_false_when_due_date_is_today(self):
        """期限が当日 → False（期限切れ扱いなし）(REQ 3.2)"""
        today = date(2026, 6, 18)
        task = Task(id=1, title="X", due_date=today)
        assert task.is_overdue(today=today) is False

    def test_is_overdue_returns_false_when_due_date_is_future(self):
        """期限が将来 → False"""
        task = Task(id=1, title="X", due_date=date(2026, 6, 20))
        assert task.is_overdue(today=date(2026, 6, 18)) is False

    def test_is_overdue_returns_false_when_due_date_is_none(self):
        """期限未設定 → False (REQ 2.2)"""
        task = Task(id=1, title="X")
        assert task.is_overdue(today=date(2026, 6, 18)) is False

    def test_is_overdue_uses_date_today_when_today_not_provided(self):
        """today 未指定時は date.today() を使う"""
        # 未来の期限日なら常に False
        task = Task(id=1, title="X", due_date=date(2099, 12, 31))
        assert task.is_overdue() is False


@pytest.fixture
def runner(tmp_path, monkeypatch):
    monkeypatch.setenv("TODO_STORAGE", str(tmp_path / "tasks.json"))
    return CliRunner()


def test_add(runner):
    result = runner.invoke(cli, ["add", "Buy milk"])
    assert result.exit_code == 0
    assert "Added: [1] Buy milk" in result.output


def test_list_empty(runner):
    result = runner.invoke(cli, ["list"])
    assert result.exit_code == 0
    assert "No tasks." in result.output


def test_list_shows_tasks(runner):
    runner.invoke(cli, ["add", "Task A"])
    runner.invoke(cli, ["add", "Task B"])
    result = runner.invoke(cli, ["list"])
    assert "Task A" in result.output
    assert "Task B" in result.output


def test_list_shows_done_status(runner):
    runner.invoke(cli, ["add", "Write tests"])
    runner.invoke(cli, ["done", "1"])
    result = runner.invoke(cli, ["list"])
    assert "[x]" in result.output


def test_done(runner):
    runner.invoke(cli, ["add", "Write tests"])
    result = runner.invoke(cli, ["done", "1"])
    assert result.exit_code == 0
    assert "Done:" in result.output


def test_done_not_found(runner):
    result = runner.invoke(cli, ["done", "99"])
    assert result.exit_code != 0


def test_delete(runner):
    runner.invoke(cli, ["add", "To delete"])
    result = runner.invoke(cli, ["delete", "1"])
    assert result.exit_code == 0
    list_result = runner.invoke(cli, ["list"])
    assert "No tasks." in list_result.output


def test_delete_not_found(runner):
    result = runner.invoke(cli, ["delete", "99"])
    assert result.exit_code != 0


def test_ids_are_sequential(runner):
    runner.invoke(cli, ["add", "First"])
    runner.invoke(cli, ["add", "Second"])
    result = runner.invoke(cli, ["list"])
    assert "[  ] 1:" in result.output or "[ ] 1:" in result.output
    assert "Second" in result.output


def test_delete_then_add_increments_id(runner):
    runner.invoke(cli, ["add", "First"])
    runner.invoke(cli, ["add", "Second"])
    runner.invoke(cli, ["delete", "1"])
    runner.invoke(cli, ["add", "Third"])
    result = runner.invoke(cli, ["list"])
    assert "Second" in result.output
    assert "Third" in result.output
    assert "First" not in result.output
