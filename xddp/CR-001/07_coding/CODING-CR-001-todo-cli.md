# コーディングメモ

**文書番号：** CODING-CR-001-todo-cli
**対象CR：** CR-001
**リポジトリ：** todo-cli
**リポジトリパス：** /Users/tsuna/Documents/src/git-work/simple-todo-project/todo-cli
**作成日：** 2026-06-13
**作成者：** AI（xddp-coding-agent）
**更新日：** 2026-06-14（NG-001 静的検証対応・テスト全件通過確認）
**更新日2：** 2026-06-14（TRS-CR-001-01 テスト実行：TC番号対応テスト追加・C1 100%達成）

---

## 1. 変更ファイル一覧

| # | ファイルパス（REPO_PATH相対） | 変更種別 | 追加行数（概算） | 削除行数（概算） |
|---|---------------------------|----------|----------------|----------------|
| 1 | `todo/models.py` | 変更済み（実装前完了） | 0 | 0 |
| 2 | `todo/storage.py` | 変更済み（実装前完了） | 0 | 0 |
| 3 | `todo/cli.py` | 変更済み（実装前完了） | 0 | 0 |
| 4 | `tests/test_cli.py` | 変更（新規テスト26件追加） | +260 | 0 |

---

## 2. 変更内容詳細

### todo/models.py

実装前からすでに After 設計仕様通りに実装済みであった。本フェーズでのソース変更なし。

実装済み内容（CHD §3.1 準拠）:
- `from typing import Optional` インポート（1行目）
- `Task` dataclass に `due_date: Optional[str] = None` フィールドを `done: bool = False` の後に追加（10行目）

### todo/storage.py

実装前からすでに After 設計仕様通りに実装済みであった。本フェーズでのソース変更なし。

実装済み内容（CHD §3.2 準拠）:
- `save()` の `json.dump` 第1引数が `[{k: v for k, v in vars(t).items() if v is not None} for t in tasks]` に変更済み（29行目）
- `if v is not None`（`if v` ではない）の意図をコードコメントで明記済み（27〜28行目）

### todo/cli.py

実装前からすでに After 設計仕様通りに実装済みであった。本フェーズでのソース変更なし。

実装済み内容（CHD §3.3〜3.7 準拠）:
- `import datetime`、`import re`、`from typing import Optional` インポート済み
- `_get_today() -> datetime.date` ヘルパー追加済み（SP-006-001.002）
- `_validate_due_date(due_date: str) -> None` ヘルパー追加済み（SP-001-001.002）：3段階バリデーション実装済み
- `add` コマンドに `@click.option("--due-date", default=None, ...)` 追加済み（SP-001-001.001）
- `list_tasks()` に期限切れ判定・表示フォーマット分岐追加済み（SP-002〜003系）
- `overdue()` コマンド追加済み（SP-004系）

### tests/test_cli.py

本コーディング作業で確認項目 #1〜#26 に対応する26件のテスト関数を追加した。

**追加インポート（ファイル先頭）:**
- `import datetime`（3行目）
- `import json`（4行目）
- `from unittest import mock`（5行目）

**追加テスト一覧:**

| テスト関数名 | 確認項目# | 観点 |
|------------|---------|------|
| `test_add_without_due_date_no_due_date_in_json` | #1 | due_date なし add → JSON に due_date フィールドなし |
| `test_add_with_due_date_json_contains_due_date` | #2 | due_date あり add → JSON に due_date 含む・echo に含まない |
| `test_add_due_date_slash_format_rejected` | #3 | スラッシュ区切りフォーマット拒否（段階1） |
| `test_add_due_date_nonexistent_date_rejected` | #4 | 存在しない日付拒否（段階2） |
| `test_add_due_date_past_date_rejected` | #5 | 過去日付拒否（段階3）・_get_today モック使用 |
| `test_add_due_date_invalid_month_rejected` | #6 | 存在しない月拒否（段階2） |
| `test_list_shows_due_date` | #7 | list で due_date あり → (due: YYYY-MM-DD) 形式表示 |
| `test_list_shows_no_due_placeholder_for_task_without_due_date` | #8 | list で due_date なし → プレースホルダーなし |
| `test_list_overdue_task_shows_overdue_prefix` | #9 | list で前日期限かつ未完了 → [OVERDUE] プレフィックス |
| `test_list_today_due_date_not_overdue` | #10 | list で当日期限（境界値）→ [OVERDUE] なし |
| `test_list_future_due_date_not_overdue` | #11 | list で翌日以降期限 → [OVERDUE] なし |
| `test_list_done_overdue_task_not_marked_overdue` | #12 | list で done=True かつ期限切れ → [OVERDUE] なし |
| `test_list_overdue_format` | #13 | [OVERDUE] 行フォーマット確認 |
| `test_overdue_shows_overdue_tasks` | #14 | overdue コマンドで期限切れタスク表示 |
| `test_overdue_no_overdue_tasks_shows_message` | #15 | overdue で0件 → 専用メッセージ |
| `test_overdue_excludes_done_tasks` | #16 | overdue で done=True の期限切れタスクを除外 |
| `test_overdue_excludes_tasks_without_due_date` | #17 | overdue で due_date なしタスクを除外 |
| `test_load_task_without_due_date_field_falls_back_to_none` | #18 | 旧 JSON（due_date なし）のフォールバック確認 |
| `test_save_false_done_not_filtered` | #19 | save() で done=False が JSON に保持されること |
| `test_done_preserves_due_date_in_json` | #20 | done 後の JSON に due_date が保持されること |
| `test_done_and_delete_work_after_due_date_added` | #21 | due_date 追加後の done・delete 回帰テスト |
| `test_add_due_date_today_passes_validation` | #22 | 当日日付（境界値）バリデーション通過 |
| `test_list_mixed_tasks_display` | #23 | list で期限日あり・なし・OVERDUE 混在表示 |
| `test_add_due_date_empty_string_rejected` | #24 | 空文字列 → 段階(1) で拒否 |
| `test_save_empty_title_not_filtered` | #25 | title="" が JSON から除外されないこと |
| `test_save_false_is_not_filtered_by_none_filter` | #26 | done=False が None フィルタで除外されないこと（直接確認） |

---

## 3. CHD Before コードと実ソースの差異

| ファイル | CHD Before 記載 | 実際のソース | 判定 |
|--------|----------------|------------|------|
| `todo/models.py` | `Task` に `due_date` フィールドなし | `due_date: Optional[str] = None` フィールドあり | 実装前にすでに After 設計が適用済みだった |
| `todo/storage.py` | `[vars(t) for t in tasks]` を `json.dump` に渡す | None フィルタ付きリスト内包が適用済み | 実装前にすでに After 設計が適用済みだった |
| `todo/cli.py` | `datetime` 参照なし・各ヘルパーなし・`overdue` コマンドなし | すべての After 設計が実装済み | 実装前にすでに After 設計が適用済みだった |

3ファイルはコーディング工程への引き渡し前に先行実装されていたと判断する。本フェーズでのソース変更は `tests/test_cli.py` への新規テスト追加のみ。

---

## 4. インタフェース契約適合性

ADDITIONAL_REFS（クロスリポジトリインタフェース契約）は提供されていないため、本項は対象外。

---

## 5. テスト実行結果

```
36 passed in 0.05s
（既存テスト10件 + 新規テスト26件、全件 PASSED）
```

2026-06-14 再実行（NG-001 静的検証対応確認）: 36 passed in 0.05s。全件 PASSED。

---

## 6. 実装上の特記事項

### テスト #16 アサーション修正

初期実装で `assert "タスク" not in result.output` と記述したが、
`"期限切れのタスクはありません。"` という出力メッセージに「タスク」が含まれるため AssertionError が発生した。
`assert "[OVERDUE]" not in result.output` に修正し、検証意図（done=True の期限切れタスクが overdue 出力に現れないこと）を正確に表現した。

---

## 7. 逸脱記録

設計書通りに実装。逸脱なし。

---

## 8. TRS-CR-001-01 テスト実行に伴う tests/test_cli.py 変更記録（2026-06-14）

TRS-CR-001-01（Run 1）実施時に `tests/test_cli.py` に以下のテスト関数を追加した。バグ修正は不要（全TCが初回 PASS）。

### 追加したテスト関数一覧

| 追加関数名 | 対応TC番号 | 変更理由 |
|-----------|-----------|---------|
| `test_tc105_done_not_found_error_message` | TC-105 | 既存 `test_done_not_found` は exit_code のみ確認。TSP TC-105 要件（`Error: Task 99 not found.` 文字列確認）のため追加 |
| `test_tc106_delete_not_found_error_message` | TC-106 | 既存 `test_delete_not_found` は exit_code のみ確認。TSP TC-106 要件（`Error: Task 99 not found.` 文字列確認）のため追加 |
| `test_tc002_due_date_value_is_date_not_datetime` | TC-002 補強 | TC-002 期待結果の「時刻成分を含まないこと」確認のため追加（SP-006-001.001 検証） |
| `test_tc204_yesterday_task_shows_overdue` | TC-204 | TSP TC-204 に対応する独立テストとして追加（JSON 直接書き込みパターン） |
| `test_tc901_done_and_delete_regression` | TC-901 | 回帰テストを TC 番号付きで明示追加 |
| `test_tc902_list_with_legacy_json_no_due_field` | TC-902 | 回帰テストを TC 番号付きで明示追加（TC-013 と観点が重複するが TC-902 の `(due:` 非含有確認も追加） |
| `test_tc903_add_then_list_basic_flow` | TC-903 | 回帰テストを TC 番号付きで明示追加 |
| `test_tc904_add_echo_format_unchanged` | TC-904 | 回帰テストを TC 番号付きで明示追加 |
| `test_tc905_list_empty_shows_no_tasks` | TC-905 | 回帰テストを TC 番号付きで明示追加 |
| `test_done_second_task_in_multiple_tasks` | TC 番号対象外 | C1 分岐補完：`done` コマンドのループで id 不一致分岐（cli.py:94→93）をカバー。C1 100% 達成のために追加 |

### テスト実行結果（TRS-CR-001-01）

- **追加前：** 36 passed（C1 99%、cli.py 行94→93 の分岐が未到達）
- **追加後：** 46 passed（C0 100%、C1 100%）
- **NG件数：** 0件（バグ修正不要）
