import datetime
import json
from unittest import mock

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


# ─────────────────────────────────────────────────────────────────────────────
# TSP-CR-001 TC番号対応テスト（TC-105・TC-106 の Error メッセージ検証）
# ─────────────────────────────────────────────────────────────────────────────

# TC-105: todo done で存在しない task_id を指定したときエラーになること
def test_tc105_done_not_found_error_message(tmp_path, monkeypatch):
    """TC-105: done コマンドで存在しない task_id を指定したとき Error メッセージが出力されること。"""
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    runner = CliRunner()
    result = runner.invoke(cli, ["done", "99"])
    assert result.exit_code != 0
    assert "Error: Task 99 not found." in result.output


# TC-106: todo delete で存在しない task_id を指定したときエラーになること
def test_tc106_delete_not_found_error_message(tmp_path, monkeypatch):
    """TC-106: delete コマンドで存在しない task_id を指定したとき Error メッセージが出力されること。"""
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    runner = CliRunner()
    result = runner.invoke(cli, ["delete", "99"])
    assert result.exit_code != 0
    assert "Error: Task 99 not found." in result.output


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


# ─────────────────────────────────────────────────────────────────────────────
# 確認項目 #1〜#26（CHD-CR-001 §7）
# ─────────────────────────────────────────────────────────────────────────────

# 確認項目 #1: --due-date なしで add したとき、JSONに due_date フィールドが含まれないこと
def test_add_without_due_date_no_due_date_in_json(tmp_path, monkeypatch):
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    runner = CliRunner()
    result = runner.invoke(cli, ["add", "タスク"])
    assert result.exit_code == 0
    assert "Added: [1] タスク" in result.output
    data = json.loads(storage_path.read_text(encoding="utf-8"))
    assert len(data) == 1
    assert "due_date" not in data[0]


# 確認項目 #2: --due-date 指定で add したとき、JSONに due_date が含まれ echo に due_date が含まれないこと
def test_add_with_due_date_json_contains_due_date(tmp_path, monkeypatch):
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    runner = CliRunner()
    with mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13)):
        result = runner.invoke(cli, ["add", "タスク", "--due-date", "2026-06-15"])
    assert result.exit_code == 0
    assert "Added: [1] タスク" in result.output
    assert "2026-06-15" not in result.output
    data = json.loads(storage_path.read_text(encoding="utf-8"))
    assert len(data) == 1
    assert data[0]["due_date"] == "2026-06-15"


# 確認項目 #3: スラッシュ区切りフォーマット（2026/06/15）は段階(1) で拒否されること
def test_add_due_date_slash_format_rejected(tmp_path, monkeypatch):
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    runner = CliRunner()
    result = runner.invoke(cli, ["add", "タスク", "--due-date", "2026/06/15"])
    assert result.exit_code != 0
    assert "期限日は YYYY-MM-DD 形式で入力してください（例: 2026-06-15）" in result.output
    assert not storage_path.exists()


# 確認項目 #4: カレンダー上に存在しない日付（2026-02-30）は段階(2) で拒否されること
def test_add_due_date_nonexistent_date_rejected(tmp_path, monkeypatch):
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    runner = CliRunner()
    result = runner.invoke(cli, ["add", "タスク", "--due-date", "2026-02-30"])
    assert result.exit_code != 0
    assert "期限日は YYYY-MM-DD 形式で入力してください（例: 2026-06-15）" in result.output
    assert not storage_path.exists()


# 確認項目 #5: 過去日付（2024-01-01）は段階(3) で拒否されること
def test_add_due_date_past_date_rejected(tmp_path, monkeypatch):
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    runner = CliRunner()
    with mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13)):
        result = runner.invoke(cli, ["add", "タスク", "--due-date", "2024-01-01"])
    assert result.exit_code != 0
    assert "期限日には本日以降の日付を入力してください（例: 2026-06-15）" in result.output
    assert not storage_path.exists()


# 確認項目 #6: 存在しない月（2026-13-01）は段階(2) で拒否されること
def test_add_due_date_invalid_month_rejected(tmp_path, monkeypatch):
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    runner = CliRunner()
    result = runner.invoke(cli, ["add", "タスク", "--due-date", "2026-13-01"])
    assert result.exit_code != 0
    assert "期限日は YYYY-MM-DD 形式で入力してください（例: 2026-06-15）" in result.output
    assert not storage_path.exists()


# 確認項目 #7: list で due_date ありタスクが (due: YYYY-MM-DD) 形式で表示されること
def test_list_shows_due_date(tmp_path, monkeypatch):
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    runner = CliRunner()
    with mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13)):
        runner.invoke(cli, ["add", "タスク", "--due-date", "2026-06-15"])
        result = runner.invoke(cli, ["list"])
    assert result.exit_code == 0
    assert "(due: 2026-06-15)" in result.output


# 確認項目 #8: list で due_date なしタスクが (due: -) 等のプレースホルダーなしで表示されること
def test_list_shows_no_due_placeholder_for_task_without_due_date(tmp_path, monkeypatch):
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    runner = CliRunner()
    runner.invoke(cli, ["add", "タスク"])
    result = runner.invoke(cli, ["list"])
    assert result.exit_code == 0
    assert "due:" not in result.output
    assert "タスク" in result.output


# 確認項目 #9: list で前日以前の期限日かつ done=False のタスクに [OVERDUE] が付与されること
def test_list_overdue_task_shows_overdue_prefix(tmp_path, monkeypatch):
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    runner = CliRunner()
    with mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13)):
        runner.invoke(cli, ["add", "タスク", "--due-date", "2026-06-14"])
    # タスクの due_date を前日 (2026-06-12) に書き換えてから list を実行する
    data = json.loads(storage_path.read_text(encoding="utf-8"))
    data[0]["due_date"] = "2026-06-12"
    storage_path.write_text(json.dumps(data), encoding="utf-8")
    with mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13)):
        result = runner.invoke(cli, ["list"])
    assert result.exit_code == 0
    assert "[OVERDUE]" in result.output
    assert "(due: 2026-06-12)" in result.output


# 確認項目 #10: list で当日の期限日（境界値）のタスクに [OVERDUE] が付与されないこと
def test_list_today_due_date_not_overdue(tmp_path, monkeypatch):
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    runner = CliRunner()
    with mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13)):
        runner.invoke(cli, ["add", "タスク", "--due-date", "2026-06-13"])
        result = runner.invoke(cli, ["list"])
    assert result.exit_code == 0
    assert "[OVERDUE]" not in result.output
    assert "(due: 2026-06-13)" in result.output


# 確認項目 #11: list で翌日以降の期限日のタスクに [OVERDUE] が付与されないこと
def test_list_future_due_date_not_overdue(tmp_path, monkeypatch):
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    runner = CliRunner()
    with mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13)):
        runner.invoke(cli, ["add", "タスク", "--due-date", "2026-06-14"])
        result = runner.invoke(cli, ["list"])
    assert result.exit_code == 0
    assert "[OVERDUE]" not in result.output
    assert "(due: 2026-06-14)" in result.output


# 確認項目 #12: list で done=True かつ期限切れタスクに [OVERDUE] が付与されず通常フォーマットになること
def test_list_done_overdue_task_not_marked_overdue(tmp_path, monkeypatch):
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    runner = CliRunner()
    with mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13)):
        runner.invoke(cli, ["add", "タスク", "--due-date", "2026-06-14"])
    # due_date を前日に書き換え、done=True にする
    data = json.loads(storage_path.read_text(encoding="utf-8"))
    data[0]["due_date"] = "2026-06-12"
    data[0]["done"] = True
    storage_path.write_text(json.dumps(data), encoding="utf-8")
    with mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13)):
        result = runner.invoke(cli, ["list"])
    assert result.exit_code == 0
    assert "[OVERDUE]" not in result.output
    assert "[x]" in result.output
    assert "(due: 2026-06-12)" in result.output


# 確認項目 #13: [OVERDUE] 表示の行フォーマットが "[OVERDUE] [ ] {id}: {title} (due: YYYY-MM-DD)" であること
def test_list_overdue_format(tmp_path, monkeypatch):
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    runner = CliRunner()
    with mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13)):
        runner.invoke(cli, ["add", "タスク", "--due-date", "2026-06-14"])
    data = json.loads(storage_path.read_text(encoding="utf-8"))
    data[0]["due_date"] = "2026-06-12"
    storage_path.write_text(json.dumps(data), encoding="utf-8")
    with mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13)):
        result = runner.invoke(cli, ["list"])
    assert "[OVERDUE] [ ] 1: タスク (due: 2026-06-12)" in result.output


# 確認項目 #14: overdue コマンドで期限切れタスクが [OVERDUE] 形式で表示されること
def test_overdue_shows_overdue_tasks(tmp_path, monkeypatch):
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    runner = CliRunner()
    with mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13)):
        runner.invoke(cli, ["add", "タスク", "--due-date", "2026-06-14"])
    data = json.loads(storage_path.read_text(encoding="utf-8"))
    data[0]["due_date"] = "2026-06-12"
    storage_path.write_text(json.dumps(data), encoding="utf-8")
    with mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13)):
        result = runner.invoke(cli, ["overdue"])
    assert result.exit_code == 0
    assert "[OVERDUE] [ ] 1: タスク (due: 2026-06-12)" in result.output


# 確認項目 #15: overdue で期限切れタスクが0件のとき専用メッセージが表示されること
def test_overdue_no_overdue_tasks_shows_message(tmp_path, monkeypatch):
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    runner = CliRunner()
    with mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13)):
        result = runner.invoke(cli, ["overdue"])
    assert result.exit_code == 0
    assert "期限切れのタスクはありません。" in result.output


# 確認項目 #16: overdue で done=True の期限切れタスクが出力に含まれないこと
def test_overdue_excludes_done_tasks(tmp_path, monkeypatch):
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    runner = CliRunner()
    with mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13)):
        runner.invoke(cli, ["add", "タスク", "--due-date", "2026-06-14"])
    data = json.loads(storage_path.read_text(encoding="utf-8"))
    data[0]["due_date"] = "2026-06-12"
    data[0]["done"] = True
    storage_path.write_text(json.dumps(data), encoding="utf-8")
    with mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13)):
        result = runner.invoke(cli, ["overdue"])
    assert result.exit_code == 0
    assert "[OVERDUE]" not in result.output
    assert "期限切れのタスクはありません。" in result.output


# 確認項目 #17: overdue で due_date なしタスクが出力に含まれないこと
def test_overdue_excludes_tasks_without_due_date(tmp_path, monkeypatch):
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    runner = CliRunner()
    # due_date なしタスクと due_date="2026-06-12"（前日）タスクを混在させる
    with mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13)):
        runner.invoke(cli, ["add", "期限なしタスク"])
        runner.invoke(cli, ["add", "期限切れタスク", "--due-date", "2026-06-14"])
    data = json.loads(storage_path.read_text(encoding="utf-8"))
    data[1]["due_date"] = "2026-06-12"
    storage_path.write_text(json.dumps(data), encoding="utf-8")
    with mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13)):
        result = runner.invoke(cli, ["overdue"])
    assert result.exit_code == 0
    assert "期限なしタスク" not in result.output
    assert "期限切れタスク" in result.output


# 確認項目 #18: due_date フィールドを持たない既存 JSON を読み込んでも TypeError が発生しないこと
def test_load_task_without_due_date_field_falls_back_to_none(tmp_path, monkeypatch):
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    # due_date フィールドを持たない JSON を直接書き込む
    storage_path.write_text(
        json.dumps([{"id": 1, "title": "旧タスク", "done": False}]), encoding="utf-8"
    )
    runner = CliRunner()
    result = runner.invoke(cli, ["list"])
    assert result.exit_code == 0
    assert "旧タスク" in result.output


# 確認項目 #19: done=False のタスクを保存したとき JSON エントリに "done": false が含まれること
def test_save_false_done_not_filtered(tmp_path, monkeypatch):
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    runner = CliRunner()
    runner.invoke(cli, ["add", "タスク"])
    data = json.loads(storage_path.read_text(encoding="utf-8"))
    assert len(data) == 1
    assert "done" in data[0]
    assert data[0]["done"] is False


# 確認項目 #20: due_date 付きタスクを done にした後の JSON エントリに due_date が保持されること
def test_done_preserves_due_date_in_json(tmp_path, monkeypatch):
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    runner = CliRunner()
    with mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13)):
        runner.invoke(cli, ["add", "タスク", "--due-date", "2026-06-15"])
    runner.invoke(cli, ["done", "1"])
    data = json.loads(storage_path.read_text(encoding="utf-8"))
    assert data[0]["done"] is True
    assert data[0]["due_date"] == "2026-06-15"


# 確認項目 #21: due_date 追加後も done・delete コマンドが正常に動作すること（回帰）
def test_done_and_delete_work_after_due_date_added(tmp_path, monkeypatch):
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    runner = CliRunner()
    with mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13)):
        runner.invoke(cli, ["add", "タスクA", "--due-date", "2026-06-15"])
        runner.invoke(cli, ["add", "タスクB"])
    done_result = runner.invoke(cli, ["done", "1"])
    assert done_result.exit_code == 0
    delete_result = runner.invoke(cli, ["delete", "2"])
    assert delete_result.exit_code == 0
    list_result = runner.invoke(cli, ["list"])
    assert "タスクA" in list_result.output
    assert "タスクB" not in list_result.output


# 確認項目 #22: 当日日付（境界値）を --due-date に指定したとき、バリデーションを通過してタスクが追加されること
def test_add_due_date_today_passes_validation(tmp_path, monkeypatch):
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    runner = CliRunner()
    with mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13)):
        result = runner.invoke(cli, ["add", "タスク", "--due-date", "2026-06-13"])
    assert result.exit_code == 0
    assert "Added: [1] タスク" in result.output
    data = json.loads(storage_path.read_text(encoding="utf-8"))
    assert data[0]["due_date"] == "2026-06-13"


# 確認項目 #23: list で期限日あり・期限日なし・OVERDUE のタスクが混在するとき各フォーマットで表示されること
def test_list_mixed_tasks_display(tmp_path, monkeypatch):
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    runner = CliRunner()
    with mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13)):
        runner.invoke(cli, ["add", "期限なし"])
        runner.invoke(cli, ["add", "未来期限", "--due-date", "2026-06-15"])
        runner.invoke(cli, ["add", "期限切れ", "--due-date", "2026-06-14"])
    # 3つ目のタスクの due_date を前日に書き換える
    data = json.loads(storage_path.read_text(encoding="utf-8"))
    data[2]["due_date"] = "2026-06-12"
    storage_path.write_text(json.dumps(data), encoding="utf-8")
    with mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13)):
        result = runner.invoke(cli, ["list"])
    assert result.exit_code == 0
    # 期限日なし
    assert "[ ] 1: 期限なし" in result.output
    assert "(due:" not in result.output.split("[ ] 1: 期限なし")[1].split("\n")[0]
    # 期限日あり・非期限切れ
    assert "[ ] 2: 未来期限 (due: 2026-06-15)" in result.output
    assert "[OVERDUE]" not in result.output.split("[ ] 2: 未来期限")[0] + result.output.split("[ ] 2: 未来期限")[1].split("\n")[0]
    # OVERDUE
    assert "[OVERDUE] [ ] 3: 期限切れ (due: 2026-06-12)" in result.output


# 確認項目 #24: --due-date "" （空文字列）は段階(1) で拒否されること
def test_add_due_date_empty_string_rejected(tmp_path, monkeypatch):
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    runner = CliRunner()
    result = runner.invoke(cli, ["add", "タスク", "--due-date", ""])
    assert result.exit_code != 0
    assert "期限日は YYYY-MM-DD 形式で入力してください（例: 2026-06-15）" in result.output
    assert not storage_path.exists()


# 確認項目 #25: title="" のタスクを保存したとき JSON エントリに "title": "" が含まれること
def test_save_empty_title_not_filtered(tmp_path, monkeypatch):
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    # 空文字タイトルを直接 JSON に書き込んで list 経由で確認する
    storage_path.parent.mkdir(parents=True, exist_ok=True)
    storage_path.write_text(
        json.dumps([{"id": 1, "title": "", "done": False}]), encoding="utf-8"
    )
    runner = CliRunner()
    # done コマンドで save() を経由させる
    runner.invoke(cli, ["done", "1"])
    data = json.loads(storage_path.read_text(encoding="utf-8"))
    assert "title" in data[0]
    assert data[0]["title"] == ""


# 確認項目 #26: done=False のタスクを save() で保存したとき、"done" フィールドが除外されないこと
def test_save_false_is_not_filtered_by_none_filter(tmp_path, monkeypatch):
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    runner = CliRunner()
    runner.invoke(cli, ["add", "タスク"])
    data = json.loads(storage_path.read_text(encoding="utf-8"))
    # done フィールドが存在し、かつ False であることを直接確認する
    assert "done" in data[0]
    assert data[0]["done"] is False
    # done コマンドで再度 save() を経由させて False が保持されるか確認
    # （別タスクを追加して新しいタスクの done=False を確認）
    runner.invoke(cli, ["add", "タスク2"])
    data2 = json.loads(storage_path.read_text(encoding="utf-8"))
    assert data2[1]["done"] is False


# ─────────────────────────────────────────────────────────────────────────────
# TSP-CR-001 TC番号対応テスト（TC-002補強・TC-204・TC-901〜TC-905 明示）
# ─────────────────────────────────────────────────────────────────────────────

# TC-002 補強: due_date の値が時刻成分を含まない文字列であること（SP-006-001.001）
def test_tc002_due_date_value_is_date_not_datetime(tmp_path, monkeypatch):
    """TC-002 補強: JSONのdue_date値がYYYY-MM-DD形式の文字列であり時刻成分を含まないこと。"""
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    runner = CliRunner()
    with mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13)):
        runner.invoke(cli, ["add", "タスク", "--due-date", "2026-06-15"])
    data = json.loads(storage_path.read_text(encoding="utf-8"))
    due_val = data[0]["due_date"]
    # 時刻成分（"T"・コロン・タイムゾーン）を含まないこと
    assert "T" not in due_val
    assert due_val == "2026-06-15"
    # YYYY-MM-DD の10文字であること
    assert len(due_val) == 10


# TC-204: 前日日付のタスクが todo list で [OVERDUE] として表示されること（境界内側）
def test_tc204_yesterday_task_shows_overdue(tmp_path, monkeypatch):
    """TC-204: 前日日付（2026-06-12）のタスクがlist で [OVERDUE] と (due: 2026-06-12) を含むこと。"""
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    storage_path.parent.mkdir(parents=True, exist_ok=True)
    storage_path.write_text(
        json.dumps([{"id": 1, "title": "タスク", "done": False, "due_date": "2026-06-12"}]),
        encoding="utf-8",
    )
    runner = CliRunner()
    with mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13)):
        result = runner.invoke(cli, ["list"])
    assert result.exit_code == 0
    assert "[OVERDUE]" in result.output
    assert "(due: 2026-06-12)" in result.output


# TC-901: due_date 追加後も add → done → delete が正常動作すること
def test_tc901_done_and_delete_regression(tmp_path, monkeypatch):
    """TC-901: due_date 追加後も done・delete コマンドが正常動作すること（回帰テスト）。"""
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    runner = CliRunner()
    # (1) add（due_date なし）
    add_result = runner.invoke(cli, ["add", "タスク"])
    assert add_result.exit_code == 0
    # (2) done
    done_result = runner.invoke(cli, ["done", "1"])
    assert done_result.exit_code == 0
    data = json.loads(storage_path.read_text(encoding="utf-8"))
    assert data[0]["done"] is True
    # (3) delete
    delete_result = runner.invoke(cli, ["delete", "1"])
    assert delete_result.exit_code == 0
    data2 = json.loads(storage_path.read_text(encoding="utf-8"))
    assert len(data2) == 0


# TC-902: todo list が due_date フィールドを持たない既存 JSON を正常表示できること
def test_tc902_list_with_legacy_json_no_due_field(tmp_path, monkeypatch):
    """TC-902: due_date フィールドなし JSON を list コマンドで正常表示できること（後方互換性）。"""
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    storage_path.parent.mkdir(parents=True, exist_ok=True)
    storage_path.write_text(
        json.dumps([{"id": 1, "title": "旧タスク", "done": False}]),
        encoding="utf-8",
    )
    runner = CliRunner()
    result = runner.invoke(cli, ["list"])
    assert result.exit_code == 0
    assert "旧タスク" in result.output
    assert "(due:" not in result.output


# TC-903: add（due_date なし）→ list の基本動作が維持されること
def test_tc903_add_then_list_basic_flow(tmp_path, monkeypatch):
    """TC-903: add コマンドへの due_date オプション追加が既存の add → list フローを壊さないこと。"""
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    runner = CliRunner()
    add_result = runner.invoke(cli, ["add", "タスク"])
    assert add_result.exit_code == 0
    list_result = runner.invoke(cli, ["list"])
    assert list_result.exit_code == 0
    assert "[ ] 1: タスク" in list_result.output


# TC-904: add コマンドの成功 echo フォーマット（Added: [N] title）が変更されていないこと
def test_tc904_add_echo_format_unchanged(tmp_path, monkeypatch):
    """TC-904: due_date オプション追加後も add 成功時の echo フォーマットが変わらないこと。"""
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    runner = CliRunner()
    result = runner.invoke(cli, ["add", "タスク"])
    assert result.exit_code == 0
    assert "Added: [1] タスク" in result.output


# TC-905: todo list でタスクが空のとき No tasks. メッセージが表示されること
def test_tc905_list_empty_shows_no_tasks(tmp_path, monkeypatch):
    """TC-905: list コマンドへの期限日・OVERDUE 表示追加が空リスト時の動作を壊さないこと。"""
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    runner = CliRunner()
    result = runner.invoke(cli, ["list"])
    assert result.exit_code == 0
    assert "No tasks." in result.output


# ─────────────────────────────────────────────────────────────────────────────
# C1 分岐網羅補完: done コマンドで複数タスクから2番目を指定（94->93 分岐をカバー）
# ─────────────────────────────────────────────────────────────────────────────

def test_done_second_task_in_multiple_tasks(runner):
    """done コマンドで複数タスクの中から2番目のタスクを完了にする（C1 分岐補完）。
    cli.py の done() ループ内で id が一致しない分岐（94->93）をカバーする。
    """
    runner.invoke(cli, ["add", "Task 1"])
    runner.invoke(cli, ["add", "Task 2"])
    result = runner.invoke(cli, ["done", "2"])
    assert result.exit_code == 0
    assert "Done: [2] Task 2" in result.output
