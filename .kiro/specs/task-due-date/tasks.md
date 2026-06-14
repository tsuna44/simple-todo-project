# Implementation Plan

- [x] 1. Task モデルに期限日フィールドを追加する
  - `Task` dataclass に `due_date: str | None = None` フィールドを追加する
  - YYYY-MM-DD 文字列または `None` を受け付ける型アノテーションを付与する
  - `Task(**item)` パターンで `due_date` フィールドがない既存 JSON データを読み込んでも `None` が自動設定される（`storage.py` の変更は不要）
  - `Task(id=1, title="test")` を生成したとき `task.due_date is None` となること
  - _Requirements: 1.1, 1.2, 5.1_

- [ ] 2. CLI コマンドを拡張する
- [x] 2.1 OVERDUE 判定ヘルパーを実装する
  - `_is_overdue(task: Task, today: date) -> bool` を `cli.py` にプライベート関数として定義する
  - `task.due_date is None` または `task.done is True` の場合に `False` を返す
  - `date.fromisoformat(task.due_date) < today` の場合に `True` を返す（本日は猶予あり）
  - `_is_overdue(Task(1, "t", done=False, due_date="2026-06-13"), date(2026, 6, 14))` が `True`、`due_date="2026-06-14"` の場合が `False` を返すこと
  - _Requirements: 3.1, 3.2, 3.3_

- [x] 2.2 `add` コマンドに `--due` オプションとバリデーションを追加する
  - `@click.option("--due", default=None, metavar="YYYY-MM-DD")` を `add` コマンドに追加する
  - `due` が指定された場合、`datetime.date.fromisoformat(due)` でバリデーションし、`ValueError` 時は `click.BadParameter` を raise する
  - `Task` 生成時に `due_date=due` を渡す
  - `todo add "task" --due 2026-07-01` を実行したとき "Added:" メッセージが表示され、続けて `todo list` に `due: 2026-07-01` が表示されること
  - `todo add "task" --due "2026/07/01"` を実行したとき `exit_code != 0` でエラーメッセージが表示されること
  - _Requirements: 1.1, 1.2, 1.3_

- [x] 2.3 `list` コマンドに期限日表示と OVERDUE マーカーを追加する
  - `list_tasks` 関数の先頭で `today = date.today()` を取得する
  - 各タスクの出力時に `due_date` が `None` でない場合、末尾に `  due: {due_date}` を追加する
  - `_is_overdue(t, today)` が `True` の場合、`due: {due_date}` の後に ` [OVERDUE]` を追加する
  - `due_date` が `None` のタスクは既存の出力形式（`[{status}] {id}: {title}`）を変更しない
  - `todo list` を実行したとき、期限切れ未完了タスクに `[OVERDUE]` が表示され、期限日なしタスクの形式が変わらないこと
  - _Requirements: 2.1, 2.2, 3.1, 3.2, 3.3, 5.2_
  - _Depends: 2.1_

- [ ] 2.4 `overdue` サブコマンドを追加する
  - `@cli.command(name="overdue")` で新しいコマンドを定義する
  - `today = date.today()` を取得し、`[t for t in tasks if _is_overdue(t, today)]` で期限切れタスクをフィルタリングする
  - 期限切れタスクが存在する場合、`list` コマンドと同フォーマットで表示する
  - 期限切れタスクが存在しない場合、`"No overdue tasks."` を表示する
  - `todo overdue` を実行したとき、期限切れ未完了タスクのみが表示され、期限内・完了済みタスクは表示されないこと
  - _Requirements: 4.1, 4.2_
  - _Depends: 2.1_

- [ ] 3. 統合テストを追加する
- [ ] 3.1 期限日設定の統合テストを追加する
  - `--due 2026-07-01` 付きの `add` でタスクが正常に保存され、`list` に `due: 2026-07-01` が表示されることを検証する
  - `--due` なしの `add` でタスクが従来形式で保存・表示されることを検証する
  - `--due "2026/07/01"`（不正形式）で `exit_code != 0` かつエラーメッセージが表示されることを検証する
  - `pytest` で3テストケースが全てパスすること
  - _Requirements: 1.1, 1.2, 1.3_

- [ ] 3.2 期限日表示と OVERDUE マーカーの統合テストを追加する
  - `monkeypatch.setattr("todo.cli.date", MockDate)` で `date.today()` を固定し、テスト実行日に依存しないようにする
  - 昨日が期限の未完了タスクを `list` したとき `[OVERDUE]` が表示されることを検証する（3.1）
  - 完了済みタスクに `[OVERDUE]` が表示されないことを検証する（3.2）
  - 本日が期限のタスクに `[OVERDUE]` が表示されないことを検証する（3.3）
  - 期限日なしタスクの表示形式が変わらないことを検証する（2.2）
  - `pytest` で4テストケースが全てパスすること
  - _Requirements: 2.1, 2.2, 3.1, 3.2, 3.3_

- [ ] 3.3 overdue コマンドと後方互換性の統合テストを追加する
  - `todo overdue` で期限切れタスクのみが表示され、期限内・完了済みタスクが除外されることを検証する（4.1）
  - 期限切れタスクが存在しない場合 `"No overdue tasks."` が表示されることを検証する（4.2）
  - `due_date` フィールドなしの JSON を `TODO_STORAGE` に直接配置し、`todo list` が正常に動作することを検証する（5.1, 5.2）
  - `pytest` で3テストケースが全てパスすること
  - _Requirements: 4.1, 4.2, 5.1, 5.2_
