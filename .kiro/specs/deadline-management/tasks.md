# Implementation Plan

- [x] 1. Task データクラスに due_date フィールドと is_overdue() メソッドを追加する
  - `due_date: date | None = None` フィールドを Task dataclass に追加する
  - `is_overdue(today: date | None = None) -> bool` メソッドを実装する（`done=False` かつ `due_date < today` の場合のみ True を返す）
  - `today` パラメータはテスト時の任意基準日注入用とし、デフォルトは `date.today()` とする
  - `Task(id=1, title="X", due_date=date(2026, 6, 15)).is_overdue(today=date(2026, 6, 18))` が True を返し、`done=True` の場合は False を返す
  - _Requirements: 1.1, 1.4, 2.1, 2.2, 2.3, 3.1, 3.2, 3.3_

- [ ] 2. Core: ストレージと CLI コマンドの期限日対応
- [x] 2.1 日付型の保存・読み込みと後方互換処理を実装する
  - `_task_to_dict(task: Task) -> dict` を実装する（`due_date` を `isoformat()` または `null` に変換）
  - `_dict_to_task(data: dict) -> Task` を実装する（`due_date` キーなし旧データは `data.get("due_date")` で `None` として補完）
  - `save()` 内の `vars(t)` を `_task_to_dict(t)` に置き換える
  - `load()` 内の `Task(**item)` を `_dict_to_task(item)` に置き換える
  - `due_date` ありタスクを save → load したとき同じ `date` 値で復元でき、`due_date` キーなし旧 JSON も正常に読み込める
  - _Requirements: 5.1, 5.2_
  - _Boundary: Storage Layer (storage.py)_

- [x] 2.2 (P) add コマンドに --due-date オプションとバリデーションを追加する
  - `@click.option("--due-date", "due_date", default=None)` を add コマンドに追加する
  - 日付形式バリデーション: `date.fromisoformat()` で変換できない場合は ClickException を発生させる
  - 過去日付バリデーション: `parsed_due < date.today()` の場合は ClickException を発生させる
  - `todo add "タスク" --due-date 2026-06-30` が exit_code=0 で完了し、`--due-date` 省略時も正常にタスクが作成される
  - _Requirements: 1.1, 1.2, 1.3, 1.4_
  - _Boundary: CLI Layer (cli.py - add command)_

- [x] 2.3 list コマンドに期限日・期限切れマーカーの表示を追加する
  - `t.is_overdue()` が True の未完了タスクに `[OVERDUE]` プレフィックスを付与する
  - 期限日ありタスクの行末に `(due: YYYY-MM-DD)` を追加する（`t.due_date.isoformat()` を使用）
  - 期限日なしタスクは既存フォーマットのまま表示する
  - `todo list` 実行時に `[OVERDUE] [ ] 1: タスク (due: 2026-06-15)`、`[ ] 2: 期限内 (due: 2026-06-30)`、`[ ] 3: 期限なし` が正しく表示される
  - _Requirements: 2.1, 2.2, 2.3, 3.1, 3.2, 3.3_
  - _Boundary: CLI Layer (cli.py - list_tasks command)_

- [x] 2.4 overdue コマンドを追加する
  - `@cli.command()` で `overdue` コマンドを新規定義する
  - `[t for t in tasks if t.is_overdue()]` で期限切れタスクをフィルタリングして一覧表示する
  - 期限切れタスクが存在しない場合は「期限切れのタスクはありません。」を表示する（exit_code=0）
  - `todo overdue` 実行時に期限切れタスクのみが表示され、期限内・完了済みタスクは含まれない
  - _Requirements: 4.1, 4.2_
  - _Boundary: CLI Layer (cli.py - overdue command)_

- [ ] 3. Validation: テストの追加
- [x] 3.1 期限日設定・表示・バリデーションのテストを追加する
  - 有効な将来日付で `add --due-date` が成功し出力に期限日が含まれることを確認する（1.1）
  - 無効な形式（例: `"2026/06/30"`）で `add --due-date` が exit_code != 0 になることを確認する（1.2）
  - 過去日付で `add --due-date` が exit_code != 0 になることを確認する（1.3）
  - `--due-date` 省略時のタスク作成が成功することを確認する（1.4）
  - `list` 出力に `due: YYYY-MM-DD` が含まれることを確認する（2.1）
  - `list` 出力の期限なしタスクに `due:` が含まれないことを確認する（2.2）
  - 全テストが `monkeypatch.setenv("TODO_STORAGE", ...)` でテスト用ストレージを分離した状態で pass する
  - _Requirements: 1.1, 1.2, 1.3, 1.4, 2.1, 2.2_

- [x] 3.2 期限切れ識別・overdue コマンド・後方互換のテストを追加する
  - 期限が昨日のタスクで `list` 出力に `[OVERDUE]` が含まれることを確認する（3.1）
  - 期限が当日のタスクで `[OVERDUE]` が含まれないことを確認する（3.2）
  - 完了済みタスクの期限が過去でも `[OVERDUE]` が含まれないことを確認する（3.3）
  - `list` で完了状態・期限日・OVERDUE マーカーが同一行に表示されることを確認する（2.3）
  - `overdue` コマンドで期限切れタスクのみが出力されることを確認する（4.1）
  - `overdue` コマンドで期限切れタスクなし時のメッセージが表示されることを確認する（4.2）
  - `due_date` キーなし旧データを JSON に直接書き込み `list` がエラーなく動作することを確認する（5.1）
  - `add --due-date` で作成後 `list` で同じ期限日が表示されることを確認する（5.2）
  - 全テストが pass する
  - _Requirements: 2.3, 3.1, 3.2, 3.3, 4.1, 4.2, 5.1, 5.2_
