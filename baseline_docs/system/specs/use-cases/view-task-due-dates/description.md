---
version: "1.0.0"
last-updated-cr: "CR-001"
last-verified-cr: "CR-001"
source: ai-inferred
related-modules:
  - todo-cli/todo
---

# ユースケース記述 — タスク一覧での期限日表示

**最終更新CR:** CR-001

---

## 1. 文書概要

| 項目 | 内容 |
|---|---|
| ユースケース名 | タスク一覧での期限日表示 |
| 関連UR | UR-002 |
| バージョン | 1.0.0 |

---

## 2. ユースケース概要

CLIユーザーが `todo list` を実行したとき、期限日が設定されているタスクには
`(due: YYYY-MM-DD)` サフィックスが表示フォーマットに追加される。
期限日なしタスクの表示フォーマットは変更されない（後方互換性維持）。

---

## 3. アクター

| アクター | 説明 |
|---|---|
| CLIユーザー | `todo list` コマンドを実行してタスク一覧を参照するエンドユーザー（CRS UR-002 に明示アクターなし・CLIエントリポイントから推定補完） |

---

## 4. 事前条件

- `todo` CLI がインストールされていること
- ストレージファイル（`tasks.json`）が存在するか、または空のタスクリストとして扱われること

---

## 5. 事後条件

- 期限日ありタスクが `[{status}] {id}: {title} (due: YYYY-MM-DD)` 形式で表示される
- 期限日なしタスクが `[{status}] {id}: {title}` 形式（既存フォーマット）で表示される
- 標準出力に全タスクが一覧表示される（タスクなしの場合は `No tasks.`）

---

## 6. 主フロー

1. CLIユーザーが `todo list` を実行する
2. `storage.load()` でタスクリストを読み込む
3. タスクリストが空の場合は `No tasks.` を出力して終了する
4. `today = _get_today()` で実行日を取得する（ループ前に1回のみ）
5. 各タスクについて:
   a. 期限切れ条件（`t.due_date is not None AND not t.done AND fromisoformat(t.due_date) < today`）を評価する
   b. 期限切れの場合は `[OVERDUE] [{status}] {id}: {title} (due: {due_date})` を出力
   c. 期限日ありかつ非期限切れの場合は `[{status}] {id}: {title} (due: {due_date})` を出力
   d. 期限日なしの場合は `[{status}] {id}: {title}` を出力

---

## 7. 代替フロー

| 条件 | 処理 |
|---|---|
| タスクリストが空 | `No tasks.` を出力して正常終了する |
| 完了済みタスク（`done=True`）かつ期限切れ | OVERDUE 判定の条件 `not t.done` が False になるため OVERDUE 判定除外。`status = "x" if t.done else " "` により `status="x"` → `[x] {id}: {title} (due: {due_date})` を出力する（SP-003-001.002） |
| 当日期限タスク（`due_date == today`） | `< today` の境界値条件により OVERDUE 表示にならない（SP-003-001.003） |

---

## 8. 例外フロー

| 条件 | 処理 |
|---|---|
| ストレージファイル不在 | `load()` が空リストを返し、`No tasks.` を出力して正常終了する |

---

## 9. 備考・制約

- 期限日ありと期限日なしのタスクが混在する場合も各タスクを正しいフォーマットで表示する
- OVERDUE 判定は `list_tasks()` と `overdue()` で同一条件を使用する（SP-003-001.001 との一貫性）
- 関連モジュール詳細: [todo-cli/todo/spec.md](../../todo-cli/todo/spec.md)
- （SPO §3 対象外・単一モジュール構成のため sequences/ は生成しない）

---

## 10. 関連ドキュメント

- UR-002 仕様: `xddp/CR-001/03_change-requirements/CRS-CR-001.md`
- モジュール仕様: [todo-cli/todo/spec.md](../../todo-cli/todo/spec.md)
- 関連ユースケース（期限切れ識別）: [../identify-overdue-tasks/description.md](../identify-overdue-tasks/description.md)

---

## 11. 変更履歴

| バージョン | CR | 日付 | 変更内容 |
|---|---|---|---|
| 1.0.0 | CR-001 | 2026-06-14 | 初版作成（CRS UR-002 + SPO-CR-001 + CHD-CR-001 から生成） |
