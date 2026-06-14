---
version: "1.0.0"
last-updated-cr: "CR-001"
last-verified-cr: "CR-001"
source: ai-inferred
related-modules:
  - todo-cli/todo
---

# ユースケース記述 — タスク一覧での期限切れタスク識別

**最終更新CR:** CR-001

---

## 1. 文書概要

| 項目 | 内容 |
|---|---|
| ユースケース名 | タスク一覧での期限切れタスク識別 |
| 関連UR | UR-003 |
| バージョン | 1.0.0 |

---

## 2. ユースケース概要

CLIユーザーが `todo list` を実行したとき、期限切れ（`due_date < 実行日` かつ `done=False`）の
タスクには `[OVERDUE]` プレフィックスが付与され、視覚的に識別できる。
完了済みタスクや当日期限タスクは OVERDUE 表示にならない。

---

## 3. アクター

| アクター | 説明 |
|---|---|
| CLIユーザー | `todo list` コマンドを実行してタスクの状態を確認するエンドユーザー（CRS UR-003 に明示アクターなし・CLIエントリポイントから推定補完） |

---

## 4. 事前条件

- `todo` CLI がインストールされていること
- 期限日付きタスクが少なくとも1件ストレージに存在すること

---

## 5. 事後条件

- 期限切れタスク（`due_date < today` かつ `done=False`）の行頭に `[OVERDUE]` が付与される
- 表示フォーマット: `[OVERDUE] [{status}] {id}: {title} (due: {due_date})`
- 完了済みタスクには `[OVERDUE]` が付与されない（SP-003-001.002）
- 当日期限タスクには `[OVERDUE]` が付与されない（SP-003-001.003）

---

## 6. 主フロー

1. CLIユーザーが `todo list` を実行する
2. `storage.load()` でタスクリストを読み込む
3. `today = _get_today()` で実行日を取得する（ループ外で1回のみ）
4. 各タスクについて OVERDUE 条件を評価する:
   - `t.due_date is not None` AND `not t.done` AND `datetime.date.fromisoformat(t.due_date) < today`
5. 条件が True のタスクを `[OVERDUE] [{status}] {id}: {title} (due: {due_date})` 形式で表示する（SP-003-001.001。なお overdue 絞り込み条件に `done=False` が含まれるため status は常に `" "` となる）
6. 条件が False のタスクは通常フォーマットで表示する

---

## 7. 代替フロー

| 条件 | 処理 |
|---|---|
| 期限切れタスクが存在しない | OVERDUE 表示なしで全タスクを通常フォーマットで表示する |
| 完了済み（`done=True`）かつ期限切れ | `not t.done` が False になるため OVERDUE 判定除外。`[x] {id}: {title} (due: {due_date})` で表示 |
| 当日期限（`due_date == today`） | `< today` の厳密比較により OVERDUE 判定除外。`[ ] {id}: {title} (due: {due_date})` で表示 |

---

## 8. 例外フロー

| 条件 | 処理 |
|---|---|
| ストレージファイル不在 | `load()` が空リストを返し、`No tasks.` を出力して正常終了する |

---

## 9. 備考・制約

- OVERDUE 判定は `datetime.date.fromisoformat()` で `datetime.date` 型に変換してから比較する（文字列比較ではなく型安全な日付比較）
- `_get_today()` ヘルパーを経由して今日の日付を取得するため、テスト時に `mock.patch("todo.cli._get_today")` で日付を固定できる
- `list` コマンドの OVERDUE 表示と `overdue` コマンドの絞り込み条件は同一ロジックを使用する（SP-003-001.001）
- 関連モジュール詳細: [todo-cli/todo/spec.md](../../todo-cli/todo/spec.md)
- （SPO §3 対象外・単一モジュール構成のため sequences/ は生成しない）

---

## 10. 関連ドキュメント

- UR-003 仕様: `xddp/CR-001/03_change-requirements/CRS-CR-001.md`
- モジュール仕様: [todo-cli/todo/spec.md](../../todo-cli/todo/spec.md)
- 関連ユースケース（期限切れ一覧）: [../list-overdue-tasks/description.md](../list-overdue-tasks/description.md)
- 関連ユースケース（期限日表示）: [../view-task-due-dates/description.md](../view-task-due-dates/description.md)

---

## 11. 変更履歴

| バージョン | CR | 日付 | 変更内容 |
|---|---|---|---|
| 1.0.0 | CR-001 | 2026-06-14 | 初版作成（CRS UR-003 + SPO-CR-001 + CHD-CR-001 から生成） |
