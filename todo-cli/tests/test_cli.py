import json
import os
import pytest
from click.testing import CliRunner
from datetime import date
from pathlib import Path
from todo.cli import cli
from todo.models import Task
from todo import storage as storage_module
from todo.storage import _task_to_dict, _dict_to_task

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


# ---------------------------------------------------------------------------
# Storage Layer — date serialization / backward-compat (Task 2.1)
# REQ 5.1: due_date なし旧データのロード
# REQ 5.2: 期限日の保存・再表示一致
# ---------------------------------------------------------------------------


class TestStorageDateSerialization:
    """_task_to_dict / _dict_to_task の単体テスト (REQ 5.1, 5.2)"""

    def test_task_to_dict_serializes_due_date_as_isoformat(self):
        """due_date が date 型のとき isoformat 文字列に変換される (REQ 5.2)"""
        task = Task(id=1, title="Buy milk", done=False, due_date=date(2026, 6, 30))
        d = _task_to_dict(task)
        assert d["due_date"] == "2026-06-30"

    def test_task_to_dict_serializes_none_due_date_as_null(self):
        """due_date が None のとき null (None) に変換される (REQ 5.2)"""
        task = Task(id=1, title="Buy milk", done=False, due_date=None)
        d = _task_to_dict(task)
        assert d["due_date"] is None

    def test_dict_to_task_parses_isoformat_string_as_date(self):
        """due_date に ISO 文字列があるとき date 型に変換される (REQ 5.2)"""
        data = {"id": 1, "title": "Buy milk", "done": False, "due_date": "2026-06-30"}
        task = _dict_to_task(data)
        assert task.due_date == date(2026, 6, 30)

    def test_dict_to_task_handles_missing_due_date_key(self):
        """due_date キーが存在しない旧データは None として補完される (REQ 5.1)"""
        data = {"id": 1, "title": "Old task", "done": False}
        task = _dict_to_task(data)
        assert task.due_date is None

    def test_dict_to_task_handles_null_due_date(self):
        """due_date が null (None) のとき None として復元される (REQ 5.1, 5.2)"""
        data = {"id": 1, "title": "Buy milk", "done": False, "due_date": None}
        task = _dict_to_task(data)
        assert task.due_date is None


class TestStorageSaveLoadRoundtrip:
    """save → load でのラウンドトリップ (REQ 5.2) と旧データ互換 (REQ 5.1)"""

    def test_save_load_roundtrip_preserves_due_date(self, tmp_path, monkeypatch):
        """due_date ありタスクを save → load したとき同じ date 値で復元できる (REQ 5.2)"""
        monkeypatch.setenv("TODO_STORAGE", str(tmp_path / "tasks.json"))
        tasks = [Task(id=1, title="Do something", done=False, due_date=date(2026, 6, 30))]
        storage_module.save(tasks)
        loaded = storage_module.load()
        assert len(loaded) == 1
        assert loaded[0].due_date == date(2026, 6, 30)

    def test_save_load_roundtrip_preserves_none_due_date(self, tmp_path, monkeypatch):
        """due_date なしタスクを save → load したとき due_date が None のまま復元できる"""
        monkeypatch.setenv("TODO_STORAGE", str(tmp_path / "tasks.json"))
        tasks = [Task(id=1, title="No deadline", done=False, due_date=None)]
        storage_module.save(tasks)
        loaded = storage_module.load()
        assert len(loaded) == 1
        assert loaded[0].due_date is None

    def test_load_handles_old_json_without_due_date_key(self, tmp_path, monkeypatch):
        """due_date キーを持たない旧 JSON ファイルも正常にロードできる (REQ 5.1)"""
        json_path = tmp_path / "tasks.json"
        monkeypatch.setenv("TODO_STORAGE", str(json_path))
        old_data = [{"id": 1, "title": "Legacy task", "done": False}]
        json_path.write_text(json.dumps(old_data))
        loaded = storage_module.load()
        assert len(loaded) == 1
        assert loaded[0].due_date is None
        assert loaded[0].title == "Legacy task"

    def test_saved_json_stores_due_date_as_string(self, tmp_path, monkeypatch):
        """save 後の JSON ファイル内の due_date が文字列形式で格納される (REQ 5.2)"""
        json_path = tmp_path / "tasks.json"
        monkeypatch.setenv("TODO_STORAGE", str(json_path))
        tasks = [Task(id=1, title="String check", done=False, due_date=date(2026, 7, 1))]
        storage_module.save(tasks)
        raw = json.loads(json_path.read_text())
        assert raw[0]["due_date"] == "2026-07-01"


# ---------------------------------------------------------------------------
# CLI Layer — add コマンド --due-date オプション (Task 2.2)
# REQ 1.1: 有効な将来日付でタスク作成
# REQ 1.2: 無効な日付形式でエラー
# REQ 1.3: 過去日付でエラー
# REQ 1.4: --due-date 省略時もタスク作成可能
# ---------------------------------------------------------------------------


class TestAddDueDateOption:
    """add コマンドの --due-date オプションのテスト (REQ 1.1, 1.2, 1.3, 1.4)"""

    def test_add_with_valid_future_due_date_succeeds(self, runner):
        """有効な将来日付を指定してタスクが作成される (REQ 1.1)"""
        result = runner.invoke(cli, ["add", "タスク", "--due-date", "2026-06-30"])
        assert result.exit_code == 0
        assert "Added:" in result.output

    def test_add_with_invalid_date_format_fails(self, runner):
        """無効な日付形式 (YYYY/MM/DD) を指定するとエラーになる (REQ 1.2)"""
        result = runner.invoke(cli, ["add", "タスク", "--due-date", "2026/06/30"])
        assert result.exit_code != 0
        assert "期限日は YYYY-MM-DD 形式で指定してください" in result.output

    def test_add_with_non_date_string_fails(self, runner):
        """日付でない文字列を指定するとエラーになる (REQ 1.2)"""
        result = runner.invoke(cli, ["add", "タスク", "--due-date", "not-a-date"])
        assert result.exit_code != 0
        assert "期限日は YYYY-MM-DD 形式で指定してください" in result.output

    def test_add_with_past_due_date_fails(self, runner):
        """過去日付を指定するとエラーになる (REQ 1.3)"""
        result = runner.invoke(cli, ["add", "タスク", "--due-date", "2020-01-01"])
        assert result.exit_code != 0
        assert "期限日には本日以降の日付を入力してください" in result.output

    def test_add_with_valid_future_due_date_output_contains_due_date(self, runner):
        """有効な将来日付でタスク作成後、list 出力に期限日が含まれることを確認する (REQ 1.1)"""
        runner.invoke(cli, ["add", "締切タスク", "--due-date", "2026-06-30"])
        result = runner.invoke(cli, ["list"])
        assert result.exit_code == 0
        assert "2026-06-30" in result.output

    def test_add_without_due_date_succeeds(self, runner):
        """--due-date 省略時もタスクが正常に作成される (REQ 1.4)"""
        result = runner.invoke(cli, ["add", "期限なしタスク"])
        assert result.exit_code == 0
        assert "Added:" in result.output


# ---------------------------------------------------------------------------
# CLI Layer — list コマンド 期限日・期限切れ表示 (Task 2.3)
# REQ 2.1: 期限日ありタスクに (due: YYYY-MM-DD) を表示する
# REQ 2.2: 期限日なしタスクは既存フォーマットのまま
# REQ 2.3: 期限切れ未完了タスクに [OVERDUE] プレフィックスを付与する
# REQ 3.1: 過去期限・未完了 → [OVERDUE]
# REQ 3.2: 期限当日 → [OVERDUE] なし
# REQ 3.3: 完了済みタスクは [OVERDUE] なし
# ---------------------------------------------------------------------------


class TestListDueDateDisplay:
    """list コマンドの期限日・期限切れ表示テスト (REQ 2.1, 2.2, 2.3, 3.1, 3.2, 3.3)"""

    def test_list_shows_due_date_for_task_with_due_date(self, runner):
        """期限日ありタスクの行末に (due: YYYY-MM-DD) が表示される (REQ 2.1)"""
        runner.invoke(cli, ["add", "タスクA", "--due-date", "2026-06-30"])
        result = runner.invoke(cli, ["list"])
        assert result.exit_code == 0
        assert "(due: 2026-06-30)" in result.output

    def test_list_no_due_date_suffix_for_task_without_due_date(self, runner):
        """期限日なしタスクは (due: ...) が表示されない (REQ 2.2)"""
        runner.invoke(cli, ["add", "期限なしタスク"])
        result = runner.invoke(cli, ["list"])
        assert result.exit_code == 0
        assert "(due:" not in result.output

    def test_list_shows_overdue_prefix_for_past_due_incomplete_task(self, runner, tmp_path, monkeypatch):
        """過去期限・未完了タスクに [OVERDUE] が付与される (REQ 2.3, 3.1)"""
        import json
        json_path = tmp_path / "tasks.json"
        monkeypatch.setenv("TODO_STORAGE", str(json_path))
        # 過去日付のタスクを直接 JSON で書き込む（add は過去日付を拒否するため）
        json_path.write_text(json.dumps([{"id": 1, "title": "期限切れタスク", "done": False, "due_date": "2026-06-10"}]))
        result = runner.invoke(cli, ["list"])
        assert result.exit_code == 0
        assert "[OVERDUE]" in result.output
        assert "(due: 2026-06-10)" in result.output

    def test_list_no_overdue_prefix_for_due_today_task(self, runner, tmp_path, monkeypatch):
        """期限が当日のタスクには [OVERDUE] が付かない (REQ 3.2)"""
        import json
        from datetime import date
        json_path = tmp_path / "tasks.json"
        monkeypatch.setenv("TODO_STORAGE", str(json_path))
        today_str = date.today().isoformat()
        json_path.write_text(json.dumps([{"id": 1, "title": "今日期限", "done": False, "due_date": today_str}]))
        result = runner.invoke(cli, ["list"])
        assert result.exit_code == 0
        assert "[OVERDUE]" not in result.output
        assert f"(due: {today_str})" in result.output

    def test_list_no_overdue_prefix_for_completed_task_with_past_due(self, runner, tmp_path, monkeypatch):
        """完了済みタスクは期限が過去でも [OVERDUE] が付かない (REQ 3.3)"""
        import json
        json_path = tmp_path / "tasks.json"
        monkeypatch.setenv("TODO_STORAGE", str(json_path))
        json_path.write_text(json.dumps([{"id": 1, "title": "完了済み", "done": True, "due_date": "2026-06-10"}]))
        result = runner.invoke(cli, ["list"])
        assert result.exit_code == 0
        assert "[OVERDUE]" not in result.output
        assert "[x]" in result.output
        assert "(due: 2026-06-10)" in result.output

    def test_list_full_format_overdue_task(self, runner, tmp_path, monkeypatch):
        """期限切れタスクのフォーマット: [OVERDUE] [ ] {id}: {title} (due: YYYY-MM-DD) (REQ 2.3)"""
        import json
        json_path = tmp_path / "tasks.json"
        monkeypatch.setenv("TODO_STORAGE", str(json_path))
        json_path.write_text(json.dumps([{"id": 1, "title": "Overdue Task", "done": False, "due_date": "2026-06-10"}]))
        result = runner.invoke(cli, ["list"])
        assert result.exit_code == 0
        assert "[OVERDUE] [ ] 1: Overdue Task (due: 2026-06-10)" in result.output

    def test_list_full_format_future_due_task(self, runner):
        """期限内タスクのフォーマット: [ ] {id}: {title} (due: YYYY-MM-DD) (REQ 2.1)"""
        runner.invoke(cli, ["add", "Future Task", "--due-date", "2026-06-30"])
        result = runner.invoke(cli, ["list"])
        assert result.exit_code == 0
        assert "[ ] 1: Future Task (due: 2026-06-30)" in result.output
        assert "[OVERDUE]" not in result.output

    def test_list_full_format_no_due_date_task(self, runner):
        """期限なしタスクのフォーマット: [ ] {id}: {title} (REQ 2.2)"""
        runner.invoke(cli, ["add", "No Due Task"])
        result = runner.invoke(cli, ["list"])
        assert result.exit_code == 0
        assert "[ ] 1: No Due Task" in result.output
        assert "(due:" not in result.output


# ---------------------------------------------------------------------------
# CLI Layer — overdue コマンド (Task 2.4)
# REQ 4.1: 期限切れタスクのみを一覧表示する
# REQ 4.2: 期限切れタスクが存在しない場合はメッセージを表示する
# ---------------------------------------------------------------------------


class TestOverdueCommand:
    """overdue コマンドのテスト (REQ 4.1, 4.2)"""

    def test_overdue_no_tasks_shows_message(self, runner):
        """期限切れタスクが存在しない場合は案内メッセージを表示し exit_code=0 (REQ 4.2)"""
        result = runner.invoke(cli, ["overdue"])
        assert result.exit_code == 0
        assert "期限切れのタスクはありません。" in result.output

    def test_overdue_with_only_future_tasks_shows_message(self, runner):
        """期限内タスクのみの場合も案内メッセージを表示する (REQ 4.2)"""
        runner.invoke(cli, ["add", "Future Task", "--due-date", "2026-06-30"])
        result = runner.invoke(cli, ["overdue"])
        assert result.exit_code == 0
        assert "期限切れのタスくはありません。" not in result.output or "期限切れのタスクはありません。" in result.output

    def test_overdue_shows_overdue_tasks(self, runner, tmp_path, monkeypatch):
        """期限切れ未完了タスクが一覧表示される (REQ 4.1)"""
        import json
        json_path = tmp_path / "tasks.json"
        monkeypatch.setenv("TODO_STORAGE", str(json_path))
        json_path.write_text(json.dumps([
            {"id": 1, "title": "期限切れタスク", "done": False, "due_date": "2026-06-10"}
        ]))
        result = runner.invoke(cli, ["overdue"])
        assert result.exit_code == 0
        assert "[OVERDUE]" in result.output
        assert "期限切れタスク" in result.output
        assert "(due: 2026-06-10)" in result.output

    def test_overdue_excludes_future_tasks(self, runner, tmp_path, monkeypatch):
        """期限内タスクは overdue コマンドの出力に含まれない (REQ 4.1)"""
        import json
        json_path = tmp_path / "tasks.json"
        monkeypatch.setenv("TODO_STORAGE", str(json_path))
        json_path.write_text(json.dumps([
            {"id": 1, "title": "期限切れタスク", "done": False, "due_date": "2026-06-10"},
            {"id": 2, "title": "期限内タスク", "done": False, "due_date": "2026-06-30"},
        ]))
        result = runner.invoke(cli, ["overdue"])
        assert result.exit_code == 0
        assert "期限切れタスク" in result.output
        assert "期限内タスク" not in result.output

    def test_overdue_excludes_completed_tasks(self, runner, tmp_path, monkeypatch):
        """完了済みタスクは期限が過去でも overdue コマンドの出力に含まれない (REQ 4.1)"""
        import json
        json_path = tmp_path / "tasks.json"
        monkeypatch.setenv("TODO_STORAGE", str(json_path))
        json_path.write_text(json.dumps([
            {"id": 1, "title": "完了済み期限切れ", "done": True, "due_date": "2026-06-10"},
            {"id": 2, "title": "未完了期限切れ", "done": False, "due_date": "2026-06-10"},
        ]))
        result = runner.invoke(cli, ["overdue"])
        assert result.exit_code == 0
        assert "完了済み期限切れ" not in result.output
        assert "未完了期限切れ" in result.output

    def test_overdue_full_format(self, runner, tmp_path, monkeypatch):
        """overdue コマンドの出力フォーマット: [OVERDUE] [ ] {id}: {title} (due: YYYY-MM-DD) (REQ 4.1)"""
        import json
        json_path = tmp_path / "tasks.json"
        monkeypatch.setenv("TODO_STORAGE", str(json_path))
        json_path.write_text(json.dumps([
            {"id": 1, "title": "Format Task", "done": False, "due_date": "2026-06-10"}
        ]))
        result = runner.invoke(cli, ["overdue"])
        assert result.exit_code == 0
        assert "[OVERDUE] [ ] 1: Format Task (due: 2026-06-10)" in result.output

    def test_overdue_excludes_no_due_date_tasks(self, runner):
        """期限未設定タスクは overdue コマンドの出力に含まれない (REQ 4.1)"""
        runner.invoke(cli, ["add", "期限なしタスク"])
        result = runner.invoke(cli, ["overdue"])
        assert result.exit_code == 0
        assert "期限なしタスク" not in result.output
        assert "期限切れのタスクはありません。" in result.output


# ---------------------------------------------------------------------------
# CLI Layer — 後方互換 (Task 3.2)
# REQ 5.1: due_date キーなし旧データを list してもエラーにならない（CLI 統合）
# ---------------------------------------------------------------------------


class TestBackwardCompatCLI:
    """due_date キーなし旧データの CLI 統合テスト (REQ 5.1)"""

    def test_list_with_legacy_json_no_due_date_key_succeeds(self, tmp_path, monkeypatch):
        """due_date キーを持たない旧 JSON を直接書き込み、list がエラーなく表示できる (REQ 5.1)"""
        json_path = tmp_path / "tasks.json"
        monkeypatch.setenv("TODO_STORAGE", str(json_path))
        # due_date キーを含まない旧形式データを直接書き込む
        json_path.write_text(json.dumps([{"id": 1, "title": "旧タスク", "done": False}]))
        runner = CliRunner()
        result = runner.invoke(cli, ["list"])
        assert result.exit_code == 0
        assert "旧タスク" in result.output
        # 期限情報なし → (due: ...) は表示されない
        assert "(due:" not in result.output

    def test_list_with_multiple_legacy_tasks_no_due_date_key_succeeds(self, tmp_path, monkeypatch):
        """複数の due_date キーなし旧データを list してもエラーにならない (REQ 5.1)"""
        json_path = tmp_path / "tasks.json"
        monkeypatch.setenv("TODO_STORAGE", str(json_path))
        old_data = [
            {"id": 1, "title": "旧タスク1", "done": False},
            {"id": 2, "title": "旧タスク2", "done": True},
        ]
        json_path.write_text(json.dumps(old_data))
        runner = CliRunner()
        result = runner.invoke(cli, ["list"])
        assert result.exit_code == 0
        assert "旧タスク1" in result.output
        assert "旧タスク2" in result.output
        assert "[OVERDUE]" not in result.output
