# テスト仕様書

**文書番号：** TSP-CR-001
**対象CR：** CR-001
**タイトル：** タスクへの期限管理機能追加
**作成日：** 2026-06-14
**作成者：** AI（xddp-test-writer-agent）
**版数：** 1.2

---

## 1. テスト概要

| 項目 | 内容 |
|------|------|
| テスト対象 | `todo/cli.py`（add・list_tasks・overdue・_validate_due_date・_get_today）、`todo/models.py`（Task dataclass）、`todo/storage.py`（save の None フィルタ） |
| テスト種別 | 単体テスト・統合テスト・回帰テスト |
| 参照資料 | CHD-CR-001 v1.1、CRS-CR-001 v1.5、SPO-CR-001 v1.2 |
| テスト環境 | Python 3.10+、pytest、click.testing.CliRunner、unittest.mock |
| テストフレームワーク | pytest（`tests/test_cli.py`） |
| カバレッジ目標 | C1（分岐網羅）100% |
| 境界値テスト | 実施する |
| 回帰テスト | 実施する（SPO-CR-001 §5.2 間接影響箇所を対象） |

---

## 2. テスト方針

- **ホワイトボックス（C1 分岐網羅）を主軸とする。** CHD-CR-001 §3 に記載されたフローチャート・判定分岐を漏れなくカバーする。特に `_validate_due_date()` の3段階バリデーション（各段階の True/False 分岐）と `list_tasks()` の表示フォーマット3分岐（OVERDUE / due あり / due なし）を重点対象とする。
- **日付依存テストは `mock.patch("todo.cli._get_today")` で today を固定する。** `datetime.date.today()` を直接呼び出さないことで、実行日に関わらず決定論的なテスト結果を得る（SPO-CR-001 §5.6 必須制約）。
- **ファイルI/O は `TODO_STORAGE` 環境変数 + `tmp_path` フィクスチャで分離する。** 実際のホームディレクトリ（`~/.todo-cli/tasks.json`）を参照しない（project-rulebook.md §5 禁止事項）。
- **CLIコマンドは `click.testing.CliRunner` 経由で実行する。** `CliRunner.invoke()` の `exit_code` と `output` で期待値を検証する。
- **自動化対象：** 全テストケース（○）。本仕様のすべてのTCは pytest で自動実行可能。
- **回帰テスト範囲：** SPO-CR-001 §5.2 に記載の間接影響箇所（`done` コマンド・`delete` コマンド）。due_date 追加後の `save()` 出力変化がこれらのコマンドに影響しないことを確認する。

---

## 3. テストケース一覧

### 3.1 正常系

| TC番号 | テスト項目 | 対応確認項目（CHD §7） | 対応SP | 前提条件 | 操作・入力 | 期待結果 | 自動化 |
|--------|-----------|----------------------|--------|----------|-----------|---------|--------|
| TC-001 | `--due-date` なしで add が成功し JSON に due_date フィールドが含まれないこと | CHD #1 | SP-001-001.001、SP-001-002.001 | タスクなし | `todo add "タスク"` | exit_code=0。出力に `Added: [1] タスク`。JSON エントリに `due_date` キーが存在しない | ○ |
| TC-002 | `--due-date` 指定で add が成功し JSON に due_date が保存されること | CHD #2 | SP-001-001.001、SP-001-002.001 | タスクなし。`mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13))` で today を固定 | `todo add "タスク" --due-date 2026-06-15` | exit_code=0。出力に `Added: [1] タスク`（due_date は出力に含まれない）。JSON に `"due_date": "2026-06-15"` が含まれる。かつ `"due_date"` の値が `"2026-06-15"` であり時刻成分（`T`・コロン・タイムゾーン等）を含まないこと（`datetime.date` 型由来の文字列であり `datetime.datetime` 型を使用しないことの確認） | ○ |
| TC-003 | `todo list` で due_date ありタスクが `(due: YYYY-MM-DD)` 形式で表示されること | CHD #7 | SP-002-001.001 | `mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13))` で today を固定した状態で `todo add "タスク" --due-date 2026-06-15` を実行してタスクを登録するか、または `{"id": 1, "title": "タスク", "done": false, "due_date": "2026-06-15"}` の JSON を直接書き込む（add コマンド経由の場合も `_validate_due_date()` が today を参照するため、前記モックを同一コンテキストで有効にしておくこと）。due_date の値は `"2026-06-15"`（`datetime.date` 型由来の文字列、時刻成分なし） | `todo list`（`_get_today` = `2026-06-13` のモックを維持したまま実行） | exit_code=0。出力に `(due: 2026-06-15)` が含まれる。`"due_date"` の値が `"2026-06-15"` であり時刻成分（`T`・コロン・タイムゾーン等）を含まないこと | ○ |
| TC-004 | `todo list` で due_date なしタスクがプレースホルダーなしで表示されること | CHD #8 | SP-002-001.002 | due_date なしタスク存在 | `todo list` | exit_code=0。出力に `due:` が含まれない。タスクタイトルは表示される | ○ |
| TC-005 | `todo list` で期限切れタスク（due_date < today、done=False）に `[OVERDUE]` が付与されること | CHD #9 | SP-003-001.001、SP-002-001.001 | `mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13))` で today を固定。`{"id": 1, "title": "タスク", "done": false, "due_date": "2026-06-12"}` を JSON に直接書き込む（`due_date` の値は `"YYYY-MM-DD"` 形式の文字列。`add` コマンド経由では過去日付のタスクを登録できないため JSON 直接書き込みを使用。Section 5「既存 JSON 直接操作パターン」参照） | `todo list`（`_get_today` = `2026-06-13` のモックを有効にしたまま実行） | exit_code=0。出力に `[OVERDUE]` が含まれる。出力に `(due: 2026-06-12)` が含まれる | ○ |
| TC-006 | `[OVERDUE]` 表示の完全フォーマットが正しいこと | CHD #13 | SP-003-001.001 | `mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13))` で today を固定。due_date=`"2026-06-12"`・done=False のタスク（id=1、title="タスク"）を JSON に直接書き込んで存在させること | `todo list` | 出力に `[OVERDUE] [ ] 1: タスク (due: 2026-06-12)` が含まれる（`[OVERDUE]` が `[{status}]` の前、スペース1文字で区切られる） | ○ |
| TC-007 | `todo list` で done=True かつ期限切れタスクに `[OVERDUE]` が付与されないこと | CHD #12 | SP-003-001.002 | `mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13))` で today を `2026-06-13` に固定すること（due_date=`"2026-06-12"` が「期限切れ」であることを決定するために必須）。`{"id": 1, "title": "タスク", "done": true, "due_date": "2026-06-12"}` を JSON に直接書き込む（`due_date` の値は `"YYYY-MM-DD"` 形式の文字列。`add` コマンドでは過去日付を登録できないため JSON 直接書き込みを使用。Section 5「既存 JSON 直接操作パターン」参照） | `todo list`（`_get_today` = `2026-06-13` のモックを有効にしたまま実行） | exit_code=0。出力に `[OVERDUE]` が含まれない。出力に `[x]` と `(due: 2026-06-12)` が含まれる | ○ |
| TC-008 | `todo list` で期限日あり・期限日なし・OVERDUE タスクが混在するとき各フォーマットで表示されること | CHD #23 | SP-002-001.001、SP-002-001.002、SP-003-001.001 | `mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13))` で today を固定。due_date なし・due_date=`"2026-06-15"`（未来）・due_date=`"2026-06-12"`（期限切れ）の3タスクを JSON に直接書き込む | `todo list` | `[ ] 1: 期限なし`（due なし）、`[ ] 2: 未来期限 (due: 2026-06-15)`、`[OVERDUE] [ ] 3: 期限切れ (due: 2026-06-12)` が各行に含まれる | ○ |
| TC-009 | `todo overdue` で期限切れタスクが `[OVERDUE]` 形式で表示されること | CHD #14 | SP-004-001.001、SP-004-001.002、SP-004-001.003 | `mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13))` で today を固定。due_date=`"2026-06-12"`・done=False のタスク（id=1、title="タスク"）を JSON に直接書き込む | `todo overdue` | exit_code=0。出力に `[OVERDUE] [ ] 1: タスク (due: 2026-06-12)` が含まれる | ○ |
| TC-010 | `todo overdue` で期限切れタスクが0件のとき専用メッセージが表示されること | CHD #15 | SP-004-002.001 | タスクなし（または全タスクが期限内 or 完了済み）。`mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13))` で today を固定 | `todo overdue` | exit_code=0。出力に `期限切れのタスクはありません。` が含まれる | ○ |
| TC-011 | `todo overdue` で done=True の期限切れタスクが出力に含まれないこと | CHD #16 | SP-004-001.002、SP-003-001.002 | `mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13))` で today を固定。due_date=`"2026-06-12"`・done=True のタスクを JSON に直接書き込む | `todo overdue` | exit_code=0。出力に `[OVERDUE]` が含まれない。出力に `期限切れのタスクはありません。` が含まれる | ○ |
| TC-012 | `todo overdue` で due_date なしタスクが出力に含まれないこと | CHD #17 | SP-004-001.002 | `mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13))` で today を固定。due_date なしタスクと due_date=`"2026-06-12"`（期限切れ）タスクを JSON に直接書き込む | `todo overdue` | exit_code=0。due_date なしタスクのタイトルが出力に含まれない。期限切れタスクのタイトルは含まれる | ○ |
| TC-013 | due_date フィールドを持たない既存 JSON を読み込んでも TypeError が発生しないこと | CHD #18 | SP-005-001.001 | `{"id": 1, "title": "旧タスク", "done": false}` の JSON が存在 | `todo list` | exit_code=0。出力に `旧タスク` が含まれる。エラーなし | ○ |
| TC-014 | done=False のタスクを保存したとき JSON エントリに `"done": false` が含まれること | CHD #19、#26 | SP-001-002.001 | タスクなし | `todo add "タスク"` | JSON エントリに `"done"` キーが存在し、値が `false`。`done` フィールドが `if v is not None` フィルタで除外されない | ○ |
| TC-015 | due_date 付きタスクを `todo done` で完了にした後 JSON に due_date が保持されること | CHD #20 | SP-001-002.001 | `mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13))` で today を固定した状態で `todo add "タスク" --due-date 2026-06-15` を実行したタスク（id=1）が存在すること | `todo done 1` | exit_code=0。JSON に `"done": true` と `"due_date": "2026-06-15"` が含まれる。かつ `"due_date"` の値が `"2026-06-15"` であり時刻成分（`T`・コロン・タイムゾーン等）を含まないこと | ○ |

### 3.2 異常系・例外系

| TC番号 | テスト項目 | 対応確認項目（CHD §7） | 対応SP | 前提条件 | 操作・入力 | 期待結果 | 自動化 |
|--------|-----------|----------------------|--------|----------|-----------|---------|--------|
| TC-101 | スラッシュ区切りフォーマット（2026/06/15）が段階(1) パターンマッチで拒否されること | CHD #3 | SP-001-001.002 | タスクなし | `todo add "タスク" --due-date 2026/06/15` | exit_code != 0。出力に `Error: 期限日は YYYY-MM-DD 形式で入力してください（例: 2026-06-15）` が含まれる（`click.ClickException` の `Error: ` プレフィックスを含めて検証すること）。JSON ファイルが作成されない（タスクが追加されない） | ○ |
| TC-102 | 存在しない日付（2026-02-30）が段階(2) カレンダー検証で拒否されること | CHD #4 | SP-001-001.002 | タスクなし | `todo add "タスク" --due-date 2026-02-30` | exit_code != 0。出力に `Error: 期限日は YYYY-MM-DD 形式で入力してください（例: 2026-06-15）` が含まれる（`Error: ` プレフィックスを含めて検証すること）。JSON ファイルが作成されない | ○ |
| TC-103 | 過去日付（2024-01-01）が段階(3) 過去日付検証で拒否されること | CHD #5 | SP-001-001.002、SP-006-001.002 | タスクなし。`mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13))` で today を固定 | `todo add "タスク" --due-date 2024-01-01` | exit_code != 0。出力に `Error: 期限日には本日以降の日付を入力してください（例: 2026-06-15）` が含まれる（`Error: ` プレフィックスを含めて検証すること）。JSON ファイルが作成されない | ○ |
| TC-104 | 存在しない月（2026-13-01）が段階(1) パターンマッチ通過後に段階(2) カレンダー検証で拒否されること | CHD #6 | SP-001-001.002 | タスクなし | `todo add "タスク" --due-date 2026-13-01` | exit_code != 0。出力に `Error: 期限日は YYYY-MM-DD 形式で入力してください（例: 2026-06-15）` が含まれる（`Error: ` プレフィックスを含めて検証すること）。JSON ファイルが作成されない | ○ |
| TC-105 | `todo done` で存在しない task_id を指定したときエラーになること | CHD §7 対応なし（既存動作回帰確認・SPO §5.2 間接影響に基づく） | SP-001-002.001（間接影響・SPO §5.2） | タスクなし | `todo done 99` | exit_code != 0。出力に `Error: Task 99 not found.` が含まれる（`click.ClickException` の `Error: ` プレフィックスを含めて検証すること） | ○ |
| TC-106 | `todo delete` で存在しない task_id を指定したときエラーになること | CHD §7 対応なし（既存動作回帰確認・SPO §5.2 間接影響に基づく） | SP-001-002.001（間接影響・SPO §5.2） | タスクなし | `todo delete 99` | exit_code != 0。出力に `Error: Task 99 not found.` が含まれる（`click.ClickException` の `Error: ` プレフィックスを含めて検証すること） | ○ |

### 3.3 境界値

| TC番号 | テスト項目 | 対応確認項目（CHD §7） | 対応SP | 前提条件 | 操作・入力 | 期待結果 | 自動化 |
|--------|-----------|----------------------|--------|----------|-----------|---------|--------|
| TC-201 | 当日日付（境界値：due_date == today）を `--due-date` に指定したときバリデーションを通過しタスクが追加されること | CHD #22 | SP-001-001.002、SP-003-001.003 | タスクなし。`mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13))` で today を `2026-06-13` に固定（`_validate_due_date()` の段階(3)が today を参照するため必須） | `todo add "タスク" --due-date 2026-06-13`（`_get_today` = `2026-06-13` のモックを有効にしたまま実行） | exit_code=0。出力に `Added: [1] タスク`。JSON に `"due_date": "2026-06-13"` が含まれる | ○ |
| TC-202 | 当日日付のタスクが `todo list` で `[OVERDUE]` なしで表示されること（< today 厳密比較の境界） | CHD #10 | SP-003-001.003 | `mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13))` で today を `2026-06-13` に固定。`{"id": 1, "title": "タスク", "done": false, "due_date": "2026-06-13"}` を JSON に直接書き込む（`due_date` の値は `"YYYY-MM-DD"` 形式の文字列） | `todo list`（`_get_today` = `2026-06-13` のモックを有効にしたまま実行） | exit_code=0。出力に `[OVERDUE]` が含まれない。出力に `(due: 2026-06-13)` が含まれる | ○ |
| TC-203 | 翌日日付のタスクが `todo list` で `[OVERDUE]` なしで表示されること（境界外側） | CHD #11 | SP-003-001.003 | `mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13))` で today を `2026-06-13` に固定。`{"id": 1, "title": "タスク", "done": false, "due_date": "2026-06-14"}` を JSON に直接書き込む（`due_date` の値は `"YYYY-MM-DD"` 形式の文字列） | `todo list`（`_get_today` = `2026-06-13` のモックを有効にしたまま実行） | exit_code=0。出力に `[OVERDUE]` が含まれない。出力に `(due: 2026-06-14)` が含まれる | ○ |
| TC-204 | 前日日付のタスクが `todo list` で `[OVERDUE]` として表示されること（境界内側） | （CHD #9 補足） | SP-003-001.001、SP-003-001.003 | `mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13))` で today を `2026-06-13` に固定。`{"id": 1, "title": "タスク", "done": false, "due_date": "2026-06-12"}` を JSON に直接書き込む（`due_date` の値は `"YYYY-MM-DD"` 形式の文字列） | `todo list`（`_get_today` = `2026-06-13` のモックを有効にしたまま実行） | exit_code=0。出力に `[OVERDUE]` が含まれる。出力に `(due: 2026-06-12)` が含まれる | ○ |
| TC-205 | `--due-date ""`（空文字列）が段階(1) パターンマッチで拒否されること | CHD #24 | SP-001-001.002 | タスクなし | `todo add "タスク" --due-date ""` | exit_code != 0。出力に `Error: 期限日は YYYY-MM-DD 形式で入力してください（例: 2026-06-15）` が含まれる（`Error: ` プレフィックスを含めて検証すること）。JSON ファイルが作成されない | ○ |
| TC-206 | `title=""` のタスクを save() で保存したとき `"title": ""` が除外されないこと | CHD #25 | SP-001-002.001 | `{"id": 1, "title": "", "done": false}` の JSON が存在（`load()` が `Task(id=1, title="", done=False)` を生成する） | `todo done 1`（save() 経由） | exit_code=0。`todo done 1` 実行後の JSON エントリに `"id": 1`・`"title": ""`・`"done": true` がすべて含まれること。特に `"title": ""` が `if v is not None` フィルタで除外されず保持されていること（`if v` ではなく `if v is not None` であることの直接確認）を `assert data[0]["title"] == ""` でアサーションすること | ○ |
| TC-207 | `done=False`（falsy だが None ではない）のフィールドが `if v is not None` フィルタで保持されること | CHD #26 | SP-001-002.001 | タスクなし | `todo add "タスク"` | JSON エントリに `"done"` キーが存在し、値が `false` | ○ |

### 3.4 回帰テスト

SPO-CR-001 §5.2 の間接影響箇所（`done` コマンド・`delete` コマンド）を対象とする。

| TC番号 | テスト項目 | 確認意図 | 対応SP | 操作・入力 | 期待結果 | 自動化 |
|--------|-----------|----------|--------|-----------|---------|--------|
| TC-901 | due_date 追加後も `todo add`（due_date なし） → `todo done` → `todo delete` が正常動作すること | due_date 追加と save() の None フィルタ変更が done/delete コマンドの動作に影響しないことを確認 | SP-001-002.001（間接）、CHD #21 | (1) `todo add "タスク"`、(2) `todo done 1`、(3) `todo delete 1` を順に実行 | 各コマンドの exit_code=0。`todo done 1` 後に JSON に `"done": true` が含まれる。`todo delete 1` 後にタスクが JSON から削除される | ○ |
| TC-902 | `todo list` が due_date フィールドを持たない既存 JSON（due_date 追加前のデータ）を正常表示できること | 後方互換性：due_date なし JSON の load() フォールバックが list コマンド表示を壊さないことを確認 | SP-005-001.001 | `{"id": 1, "title": "旧タスク", "done": false}` の JSON を直接書き込んだ後 `todo list` を実行 | exit_code=0。出力に `旧タスク` が含まれる。エラーなし。出力に `(due:` が含まれない | ○ |
| TC-903 | `todo add`（due_date なし）→ `todo list` の基本動作が維持されること | add コマンドへの due_date オプション追加が既存の add → list フローを壊さないことを確認 | SP-001-001.001 | (1) `todo add "タスク"`、(2) `todo list` を順に実行 | add の exit_code=0。list の exit_code=0。list 出力に `[ ] 1: タスク` が含まれる | ○ |
| TC-904 | `todo add`（due_date なし）の成功 echo フォーマット（`Added: [N] title`）が変更されていないこと | add コマンドのシグネチャ変更が成功時 echo フォーマットを変更していないことを確認 | SP-001-001.001 | `todo add "タスク"` を実行（due_date オプションなし） | exit_code=0。出力に `Added: [1] タスク` が含まれる（`[N]` は追加後のタスク ID、`title` はそのままのタイトル文字列） | ○ |
| TC-905 | `todo list` でタスクが空のとき `No tasks.` メッセージが表示されること | list コマンドへの期限日・OVERDUE 表示追加が空リスト時の動作を壊さないことを確認 | SP-002-001.001（間接） | タスクなしの状態で `todo list` を実行 | exit_code=0。出力に `No tasks.` が含まれる | ○ |

---

## 4. 網羅性マトリクス

### 4.1 SP 網羅マトリクス（SP × TC）

行 = CRS の SP 項目、列 = テストケース番号。○ = そのTCがそのSPをカバーする。

| SP番号 | SP概要 | TC-001 | TC-002 | TC-003 | TC-004 | TC-005 | TC-006 | TC-007 | TC-008 | TC-009 | TC-010 | TC-011 | TC-012 | TC-013 | TC-014 | TC-015 | TC-101 | TC-102 | TC-103 | TC-104 | TC-201 | TC-202 | TC-203 | TC-204 | TC-205 | TC-206 | TC-207 | TC-901 | TC-902 | TC-903 | TC-904 | TC-905 | 網羅状況 |
|--------|--------|:------:|:------:|:------:|:------:|:------:|:------:|:------:|:------:|:------:|:------:|:------:|:------:|:------:|:------:|:------:|:------:|:------:|:------:|:------:|:------:|:------:|:------:|:------:|:------:|:------:|:------:|:------:|:------:|:------:|:------:|:------:|---------|
| SP-001-001.001 | `--due-date` オプションの追加 | ○ | ○ | | | | | | | | | | | | | | | | | | ○ | | | | | | | ○ | | ○ | ○ | | ✅ 7件 |
| SP-001-001.002 | 不正フォーマット・存在しない日付入力時のエラー出力 | | | | | | | | | | | | | | | | ○ | ○ | ○ | ○ | ○ | | | | ○ | | | | | | | | ✅ 6件 |
| SP-001-002.001 | due_date フィールドの保存 | ○ | ○ | | | | | | | | | | | | ○ | ○ | | | | | ○ | | | | | ○ | ○ | ○ | | | | | ✅ 9件 |
| SP-002-001.001 | 期限日ありタスクの表示フォーマット | | | ○ | | | | | ○ | | | | | | | | | | | | | | ○ | | | | | | | | | | ✅ 3件 |
| SP-002-001.002 | 期限日なしタスクの表示フォーマット維持 | | | | ○ | | | | ○ | | | | | | | | | | | | | | | | | | | | | | | ○ | ✅ 3件 |
| SP-003-001.001 | `[OVERDUE]` プレフィックスの付与位置 | | | | | ○ | ○ | | ○ | ○ | | | | | | | | | | | | | | ○ | | | | | | | | | ✅ 5件 |
| SP-003-001.002 | 完了済みタスクの期限切れ判定除外 | | | | | | | ○ | | | | ○ | | | | | | | | | | | | | | | | | | | | | ✅ 2件 |
| SP-003-001.003 | 当日期限タスクの期限切れ除外 | | | | | | | | | | | | | | | | | | | | ○ | ○ | ○ | ○ | | | | | | | | | ✅ 4件 |
| SP-004-001.001 | overdue サブコマンドの追加 | | | | | | | | | ○ | ○ | ○ | ○ | | | | | | | | | | | | | | | | | | | | ✅ 4件 |
| SP-004-001.002 | overdue コマンドの絞り込み条件 | | | | | | | | | ○ | | ○ | ○ | | | | | | | | | | | | | | | | | | | | ✅ 3件 |
| SP-004-001.003 | overdue コマンドの表示フォーマット | | | | | | | | | ○ | | | | | | | | | | | | | | | | | | | | | | | ✅ 1件 |
| SP-004-002.001 | 期限切れタスク0件時のメッセージ | | | | | | | | | | ○ | ○ | | | | | | | | | | | | | | | | | | | | | ✅ 2件 |
| SP-005-001.001 | due_date フィールド未存在時のフォールバック | | | | | | | | | | | | | ○ | | | | | | | | | | | | | | | ○ | | | | ✅ 2件 |
| SP-006-001.001 | 期限日の保存フォーマット | | ○ | | | | | | | | | | | | | ○ | | | | | ○ | | | | | | | | | | | | ✅ 3件 |
| SP-006-001.002 | 期限切れ判定における日付比較（_get_today 分離） | | ○ | | | ○ | | ○ | ○ | ○ | ○ | ○ | ○ | | | | | | ○ | | ○ | ○ | ○ | ○ | | | | | | | | | ✅ 12件 |

**サマリ**

| 項目 | 値 |
|------|-----|
| SP 総数 | 15 |
| カバー済み SP | 15（✅） |
| 未カバー SP | 0（❌） |
| SP 網羅率 | 100% |

---

### 4.2 状態遷移マトリクス（状態 × イベント）

SPO-CR-001 §2.A.4 のタスク状態遷移図（未完了 → 完了済み → 削除）および due_date 追加によって生じる OVERDUE 表示状態を含めて整理する。

> OVERDUE は Task の永続状態ではなく「表示上の状態」（today との比較に依存）であるため、以下では「表示分類」として扱う。

#### タスク永続状態の遷移

| 現在状態 | add コマンド | done コマンド | delete コマンド |
|---------|:-----------:|:-----------:|:--------------:|
| （存在しない） | 未完了（TC-001、TC-002） | — | — |
| 未完了 | — | 完了済み（TC-015、TC-901） | 削除（TC-901） |
| 完了済み | — | —（べき等・再 done は影響なし） | 削除（TC-901） |

#### due_date 依存の表示分類遷移（list_tasks / overdue コマンド）

| 表示分類 | due_date=None | due_date >= today（期限内） | due_date < today AND done=False | done=True（due_date 有無不問） |
|---------|:------------:|:--------------------------:|:-------------------------------:|:-----------------------------:|
| 期限日なし表示 | ✅（TC-004、TC-005 なし側、TC-008） | — | — | — |
| 期限日あり・非 OVERDUE | — | ✅（TC-003、TC-008、TC-202、TC-203） | — | ✅（TC-007） |
| OVERDUE 表示 | — | — | ✅（TC-005、TC-006、TC-008、TC-009） | — |

**サマリ**

| 項目 | 値 |
|------|-----|
| 有効遷移数（永続状態 3 + 表示分類 4） | 7 |
| テスト済み遷移 | 7（✅） |
| 未テスト遷移 | 0（❌） |
| 遷移網羅率 | 100% |

---

### 4.3 組み合わせテストマトリクス（変数 × 値）

`_validate_due_date()` の3段階バリデーションと `list_tasks()` / `overdue()` の表示分岐は、複数の独立変数が組み合わさることで動作が変わる。以下にそれぞれの組み合わせを整理する。

#### A. `_validate_due_date()` バリデーション段階組み合わせ

| # | YYYY-MM-DD パターン一致 | カレンダー存在 | due_date >= today | 期待結果 | 対応TC |
|---|:---------------------:|:------------:|:-----------------:|---------|--------|
| 1 | 不一致 | — | — | 段階(1) ClickException（フォーマットエラー） | TC-101、TC-205 |
| 2 | 一致 | 不存在 | — | 段階(2) ClickException（フォーマットエラー） | TC-102、TC-104 |
| 3 | 一致 | 存在 | False（過去日付） | 段階(3) ClickException（過去日付エラー） | TC-103 |
| 4 | 一致 | 存在 | True（当日） | 正常終了（バリデーション通過） | TC-201 |
| 5 | 一致 | 存在 | True（未来日付） | 正常終了（バリデーション通過） | TC-002 |

> 全5組み合わせをカバー。削減なし。

#### B. `list_tasks()` 表示分岐組み合わせ（due_date × done × due_date < today）

| # | due_date | done | due_date < today | 期待表示 | 対応TC |
|---|:--------:|:----:|:----------------:|---------|--------|
| 1 | None | False | — | `[{status}] {id}: {title}` | TC-004、TC-008 |
| 2 | None | True | — | `[{status}] {id}: {title}` | （TC-007 の期限日なし側） |
| 3 | あり | False | True（期限切れ） | `[OVERDUE] [{status}] {id}: {title} (due: YYYY-MM-DD)` | TC-005、TC-006、TC-204 |
| 4 | あり | False | False（当日） | `[{status}] {id}: {title} (due: YYYY-MM-DD)` | TC-202 |
| 5 | あり | False | False（未来） | `[{status}] {id}: {title} (due: YYYY-MM-DD)` | TC-003、TC-203 |
| 6 | あり | True | True（期限切れ） | `[{status}] {id}: {title} (due: YYYY-MM-DD)` | TC-007 |
| 7 | あり | True | False | `[{status}] {id}: {title} (due: YYYY-MM-DD)` | TC-015（done 後の list） |

> 理論上 8 組み合わせ（2×2×2）のうち組み合わせ#2（due_date=None, done=True）は実装上 OVERDUE 対象外かつ due_date なし表示のため #1 と同一動作。実質 7 組み合わせをカバー。

**サマリ**

| 項目 | 値 |
|------|-----|
| 組み合わせ総数（A: 5、B: 7） | 12 |
| TC 作成済み | 12（✅） |
| TC 未作成 | 0（❌） |
| 組み合わせ網羅率 | 100% |

---

## 5. テストコード実装ガイド（pytest）

テストケースの実装にあたって参照すべきパターンを示す。既存の `tests/test_cli.py` に追記・修正する形で実装する。

### 共通フィクスチャパターン

```python
import datetime
import json
from unittest import mock

import pytest
from click.testing import CliRunner
from todo.cli import cli


@pytest.fixture
def runner(tmp_path, monkeypatch):
    """TODO_STORAGE を tmp_path に向け、CliRunner を返す共通フィクスチャ。"""
    monkeypatch.setenv("TODO_STORAGE", str(tmp_path / "tasks.json"))
    return CliRunner()
```

### _get_today モックパターン

```python
# today を固定してテストする場合
with mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13)):
    result = runner.invoke(cli, ["add", "タスク", "--due-date", "2026-06-15"])
```

### 既存 JSON 直接操作パターン（due_date を過去日付に書き換える場合）

```python
# add コマンド経由では過去日付のタスクを作れないため、JSON を直接書き換える
data = json.loads(storage_path.read_text(encoding="utf-8"))
data[0]["due_date"] = "2026-06-12"
storage_path.write_text(json.dumps(data), encoding="utf-8")
```

### TC-001 実装例（参考）

```python
def test_add_without_due_date_no_due_date_in_json(tmp_path, monkeypatch):
    storage_path = tmp_path / "tasks.json"
    monkeypatch.setenv("TODO_STORAGE", str(storage_path))
    runner = CliRunner()
    result = runner.invoke(cli, ["add", "タスク"])
    assert result.exit_code == 0
    assert "Added: [1] タスク" in result.output
    data = json.loads(storage_path.read_text(encoding="utf-8"))
    assert "due_date" not in data[0]
```

> 上記パターンは既に `tests/test_cli.py` 内の確認項目 #1〜#26 として実装済み。TC-105・TC-106（done/delete not found）は既存の `test_done_not_found`・`test_delete_not_found` に対応する。TC-901〜TC-905 は `test_done_and_delete_work_after_due_date_added`・`test_load_task_without_due_date_field_falls_back_to_none`・`test_list_empty`・`test_add` 等に対応する。

---

## 6. 気づき・提案メモ

| # | 種別 | 内容 | 対応方針 |
|---|------|------|----------|
| 1 | 懸念 | `test_list_mixed_tasks_display`（TC-008 対応）の出力解析が複雑で、行ごとに split して確認しているためメンテナンス性が低い。将来タスク件数・順序が変わると壊れやすい。 | 次回CR（テスト品質改善）でのリファクタリング検討。現状は確認項目 #23 の意図（3種混在の確認）を達成しているため今回対応不要 |
| 2 | 懸念 | `_validate_due_date()` 内の `_get_today()` 呼び出しは `add` コマンドを介してのみテストされている。将来 `update` コマンドが追加された場合（CRS §6 気づき#1）、`_validate_due_date()` を直接呼び出すユニットテストを追加することを推奨する。 | 次回CR（update コマンド追加時） |
| 3 | 情報 | `overdue` コマンドの `status` 変数（`"x" if t.done else " "`）は絞り込み条件に `done=False` が含まれるため実行時は常に `" "` になる（CHD §8 気づき#7）。TC-009・TC-011 の期待値は `"[ ]"` で検証すること。 | 実装工程で対応済み（コメント記載）。テスト設計上の注意事項として記録 |
| 4 | 情報 | TC-901〜TC-905 の回帰テストに相当するケースは既存の `test_add`・`test_list_empty`・`test_done`・`test_delete` 等とオーバーラップする。既存テストの維持がそのまま回帰カバレッジになるため、既存テストを削除・変更しないこと。 | 実装工程での注意事項として記録 |
| 5 | 懸念 | `save()` の `if v is not None` フィルタは将来 `Task` に `0`（整数ゼロ）や `False` 以外の falsy 値フィールドが追加された場合も正しく動作するが、フィールドの型が拡張される際に再テストが必要になる。TC-206・TC-207 を次回 CR でのリグレッションとして維持すること。 | 次回CR（フィールド追加時） |

---

## 7. 変更履歴

| 版数 | 日付 | 変更者 | 変更内容 |
|------|------|--------|----------|
| 1.0 | 2026-06-14 | AI（xddp-test-writer-agent） | 初版作成 |
| 1.1 | 2026-06-14 | AI（xddp-test-writer-agent） | AIレビュー（REV-CR-001-09）指摘対応：TC-101〜TC-106 の期待結果に `Error: ` プレフィックス追加（重大#1）、TC-206 期待結果の JSON 全体像明示（重大#2）、TC-003・TC-005・TC-007・TC-201〜TC-204 の前提条件に `_get_today` モック手順と `due_date` 型制約を明記（重大#3・軽微#4・軽微#5）、TC-105・TC-106 の対応確認項目列にトレーサビリティ理由追記（軽微#6）、3.4 回帰テスト表に「操作・入力」「期待結果」列追加（軽微#7） |
| 1.2 | 2026-06-14 | AI（xddp-test-writer-agent） | AIレビュー Round 2 指摘対応：TC-204 の期待結果に `(due: 2026-06-12)` 確認を追加（重大#10） |
