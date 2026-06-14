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


# Task 2.1: _is_overdue helper function tests
from datetime import date as _date


def test_is_overdue_past_due_date_returns_true():
    """期限が今日より前の場合は True を返す（3.1, 3.2）"""
    from todo.cli import _is_overdue
    from todo.models import Task
    task = Task(1, "t", done=False, due_date="2026-06-13")
    assert _is_overdue(task, _date(2026, 6, 14)) is True


def test_is_overdue_today_due_date_returns_false():
    """期限が今日の場合は猶予ありで False を返す（3.2）"""
    from todo.cli import _is_overdue
    from todo.models import Task
    task = Task(1, "t", done=False, due_date="2026-06-14")
    assert _is_overdue(task, _date(2026, 6, 14)) is False


def test_is_overdue_future_due_date_returns_false():
    """期限が今日より後の場合は False を返す（3.2）"""
    from todo.cli import _is_overdue
    from todo.models import Task
    task = Task(1, "t", done=False, due_date="2026-06-15")
    assert _is_overdue(task, _date(2026, 6, 14)) is False


def test_is_overdue_no_due_date_returns_false():
    """due_date が None の場合は False を返す（3.3）"""
    from todo.cli import _is_overdue
    from todo.models import Task
    task = Task(1, "t", done=False, due_date=None)
    assert _is_overdue(task, _date(2026, 6, 14)) is False


def test_is_overdue_done_task_returns_false():
    """完了済みタスクは期限切れでも False を返す（3.1）"""
    from todo.cli import _is_overdue
    from todo.models import Task
    task = Task(1, "t", done=True, due_date="2026-06-13")
    assert _is_overdue(task, _date(2026, 6, 14)) is False


# Task 2.2: --due option on add command
def test_add_with_due_date_succeeds(runner):
    """--due オプションで有効な日付を指定した場合、正常に追加される（要件1.1, 1.2）"""
    result = runner.invoke(cli, ["add", "Buy milk", "--due", "2026-07-01"])
    assert result.exit_code == 0
    assert "Added:" in result.output


def test_add_with_due_date_persists(runner):
    """--due で追加されたタスクの due_date がストレージに保存される（要件1.2）"""
    runner.invoke(cli, ["add", "Buy milk", "--due", "2026-07-01"])
    from todo.storage import load
    tasks = load()
    assert tasks[0].due_date == "2026-07-01"


def test_add_without_due_date_due_date_is_none(runner):
    """--due を省略した場合、due_date は None になる（要件1.3）"""
    runner.invoke(cli, ["add", "No due task"])
    from todo.storage import load
    tasks = load()
    assert tasks[0].due_date is None


def test_add_invalid_due_date_slash_format_fails(runner):
    """スラッシュ区切りの日付は不正フォーマットとしてエラーになる（要件1.3）"""
    result = runner.invoke(cli, ["add", "Task", "--due", "2026/07/01"])
    assert result.exit_code != 0
    assert "Invalid value" in result.output or "Error" in result.output


def test_add_invalid_due_date_wrong_string_fails(runner):
    """不正な文字列を --due に渡すとエラーになる（要件1.3）"""
    result = runner.invoke(cli, ["add", "Task", "--due", "not-a-date"])
    assert result.exit_code != 0
    assert "Invalid value" in result.output or "Error" in result.output


# Task 2.3: list command due_date display and OVERDUE marker tests
from datetime import date as _real_date


class _MockDate(_real_date):
    """date.today() を固定するためのモッククラス。"""
    _today = _real_date(2026, 6, 14)

    @classmethod
    def today(cls):
        return cls._today


def test_list_shows_due_date_when_set(runner):
    """期限日ありタスクのリスト表示に due: YYYY-MM-DD が含まれる（要件2.1）"""
    runner.invoke(cli, ["add", "Task with due", "--due", "2026-07-01"])
    result = runner.invoke(cli, ["list"])
    assert result.exit_code == 0
    assert "due: 2026-07-01" in result.output


def test_list_no_due_date_format_unchanged(runner):
    """期限日なしタスクのリスト表示形式が変わらない（要件2.2, 5.2）"""
    runner.invoke(cli, ["add", "No due task"])
    result = runner.invoke(cli, ["list"])
    assert result.exit_code == 0
    assert "[ ] 1: No due task" in result.output
    assert "due:" not in result.output


def test_list_overdue_marker_shown_for_overdue_task(runner, monkeypatch):
    """昨日が期限の未完了タスクに [OVERDUE] が表示される（要件3.1）"""
    monkeypatch.setattr("todo.cli.date", _MockDate)
    runner.invoke(cli, ["add", "Overdue task", "--due", "2026-06-13"])
    result = runner.invoke(cli, ["list"])
    assert result.exit_code == 0
    assert "[OVERDUE]" in result.output
    assert "due: 2026-06-13" in result.output


def test_list_overdue_marker_not_shown_for_done_task(runner, monkeypatch):
    """完了済みタスクは期限切れでも [OVERDUE] が表示されない（要件3.2）"""
    monkeypatch.setattr("todo.cli.date", _MockDate)
    runner.invoke(cli, ["add", "Done overdue", "--due", "2026-06-13"])
    runner.invoke(cli, ["done", "1"])
    result = runner.invoke(cli, ["list"])
    assert result.exit_code == 0
    assert "[OVERDUE]" not in result.output


def test_list_overdue_marker_not_shown_for_today_due(runner, monkeypatch):
    """本日が期限の未完了タスクに [OVERDUE] が表示されない（要件3.3）"""
    monkeypatch.setattr("todo.cli.date", _MockDate)
    runner.invoke(cli, ["add", "Due today", "--due", "2026-06-14"])
    result = runner.invoke(cli, ["list"])
    assert result.exit_code == 0
    assert "[OVERDUE]" not in result.output
    assert "due: 2026-06-14" in result.output


# Task 2.4: overdue command tests
def test_overdue_shows_no_overdue_tasks_when_none(runner, monkeypatch):
    """期限切れタスクが存在しないとき "No overdue tasks." を表示する（要件4.2）"""
    monkeypatch.setattr("todo.cli.date", _MockDate)
    result = runner.invoke(cli, ["overdue"])
    assert result.exit_code == 0
    assert "No overdue tasks." in result.output


def test_overdue_shows_no_overdue_tasks_when_all_future(runner, monkeypatch):
    """期限内タスクのみの場合 "No overdue tasks." を表示する（要件4.2）"""
    monkeypatch.setattr("todo.cli.date", _MockDate)
    runner.invoke(cli, ["add", "Future task", "--due", "2026-06-15"])
    result = runner.invoke(cli, ["overdue"])
    assert result.exit_code == 0
    assert "No overdue tasks." in result.output


def test_overdue_shows_overdue_tasks_only(runner, monkeypatch):
    """期限切れタスクのみが表示され、期限内タスクは表示されない（要件4.1）"""
    monkeypatch.setattr("todo.cli.date", _MockDate)
    runner.invoke(cli, ["add", "Overdue task", "--due", "2026-06-13"])
    runner.invoke(cli, ["add", "Future task", "--due", "2026-06-15"])
    result = runner.invoke(cli, ["overdue"])
    assert result.exit_code == 0
    assert "Overdue task" in result.output
    assert "Future task" not in result.output
    assert "[OVERDUE]" in result.output


def test_overdue_does_not_show_done_tasks(runner, monkeypatch):
    """完了済みタスクは期限切れでも表示されない（要件4.1、_is_overdue の挙動）"""
    monkeypatch.setattr("todo.cli.date", _MockDate)
    runner.invoke(cli, ["add", "Done overdue", "--due", "2026-06-13"])
    runner.invoke(cli, ["done", "1"])
    result = runner.invoke(cli, ["overdue"])
    assert result.exit_code == 0
    assert "No overdue tasks." in result.output


def test_overdue_output_format_matches_list(runner, monkeypatch):
    """overdue コマンドの出力フォーマットが list コマンドと同一である（設計書 overdue command 出力フォーマット）"""
    monkeypatch.setattr("todo.cli.date", _MockDate)
    runner.invoke(cli, ["add", "Overdue task", "--due", "2026-06-13"])
    result = runner.invoke(cli, ["overdue"])
    assert result.exit_code == 0
    assert "[ ] 1: Overdue task  due: 2026-06-13 [OVERDUE]" in result.output


# Task 3.3: Backward compatibility — JSON without due_date field (Requirement 5)
def test_backward_compat_no_due_date_in_json(tmp_path, monkeypatch):
    """due_date フィールドなしの既存データが正常に読み込まれる（要件5.1, 5.2）"""
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    # due_date フィールドなしの旧形式 JSON を直接配置
    import json
    storage_path.write_text(json.dumps([
        {"id": 1, "title": "Old task", "done": False}
    ]))
    runner = CliRunner()
    result = runner.invoke(cli, ["list"])
    assert result.exit_code == 0
    assert "Old task" in result.output
    assert "[ ] 1: Old task" in result.output  # 従来形式で表示
    assert "due:" not in result.output  # due_date なし
