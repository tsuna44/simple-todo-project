import pytest
from click.testing import CliRunner
from todo.cli import cli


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


# Task 1: Task dataclass due_date field tests
def test_task_due_date_defaults_to_none():
    from todo.models import Task
    task = Task(id=1, title="test")
    assert task.due_date is None


def test_task_due_date_accepts_date_string():
    from todo.models import Task
    task = Task(id=1, title="test", due_date="2026-07-01")
    assert task.due_date == "2026-07-01"


def test_task_due_date_accepts_none_explicitly():
    from todo.models import Task
    task = Task(id=1, title="test", due_date=None)
    assert task.due_date is None


def test_task_backward_compat_no_due_date_in_dict():
    from todo.models import Task
    item = {"id": 1, "title": "Old task", "done": False}
    task = Task(**item)
    assert task.due_date is None
