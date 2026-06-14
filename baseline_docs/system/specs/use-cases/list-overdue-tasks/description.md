---
version: "1.0.0"
last-updated-cr: "CR-001"
last-verified-cr: "CR-001"
source: ai-inferred
related-modules:
  - todo-cli/todo
---

# ユースケース記述 — 期限切れタスクのみの一覧表示

**最終更新CR:** CR-001

---

## 1. 文書概要

| 項目 | 内容 |
|---|---|
| ユースケース名 | 期限切れタスクのみの一覧表示 |
| 関連UR | UR-004 |
| バージョン | 1.0.0 |

---

## 2. ユースケース概要

CLIユーザーが `todo overdue` を実行したとき、期限切れ（`due_date < 実行日` かつ `done=False`）の
タスクのみを絞り込んで `[OVERDUE]` プレフィックス付きで一覧表示する。
期限切れタスクが存在しない場合は `期限切れのタスクはありません。` を出力する。

---

## 3. アクター

| アクター | 説明 |
|---|---|
| CLIユーザー | `todo overdue` コマンドを実行して期限切れタスクを確認するエンドユーザー（CRS UR-004 に明示アクターなし・CLIエントリポイントから推定補完） |

---

## 4. 事前条件

- `todo` CLI がインストールされていること
- ストレージファイル（`tasks.json`）へのアクセス権があること（不在時は空リストとして扱われる）

---

## 5. 事後条件

- 期限切れタスク（`due_date < today` かつ `done=False`）のみが `[OVERDUE] [ ] {id}: {title} (due: {due_date})` 形式で表示される
- 期限切れタスクが0件の場合は `期限切れのタスクはありません。` が標準出力に出力される
- 完了済みタスク・期限日なしタスク・当日期限タスクは出力に含まれない

---

## 6. 主フロー

1. CLIユーザーが `todo overdue` を実行する
2. `storage.load()` でタスクリストを読み込む
3. `today = _get_today()` で実行日を取得する
4. 絞り込み条件でフィルタする: `t.due_date is not None AND not t.done AND fromisoformat(t.due_date) < today`
5. 絞り込み結果が1件以上の場合: 各タスクを `[OVERDUE] [{status}] {id}: {title} (due: {due_date})` で表示する（絞り込み条件に `done=False` が含まれるため status は常に `" "` となる）
6. 絞り込み結果が0件の場合: `期限切れのタスクはありません。` を表示する

---

## 7. 代替フロー

| 条件 | 処理 |
|---|---|
| 期限切れタスクが0件 | `期限切れのタスクはありません。` を標準出力に出力して正常終了する（SP-004-002.001） |

---

## 8. 例外フロー

| 条件 | 処理 |
|---|---|
| ストレージファイル不在 | `load()` が空リストを返し、絞り込み結果が0件となり `期限切れのタスクはありません。` を出力する |

---

## 9. 備考・制約

- `overdue` コマンドの絞り込み条件は `list` コマンドの OVERDUE 表示条件と同一（SP-004-001.002・SP-003-001.001）
- `status` 変数（`"x" if t.done else " "`）を計算するが、絞り込み条件に `done=False` が含まれるため常に `" "` となる
- `_get_today()` ヘルパーを経由するため、テスト時に `mock.patch("todo.cli._get_today")` で日付を固定可能（SP-006-001.002）
- 当日期限タスクは絞り込まれない（`< today` の厳密比較による境界値仕様・SP-004-001.002）
- 関連モジュール詳細: [todo-cli/todo/spec.md](../../todo-cli/todo/spec.md)
- （SPO §3 対象外・単一モジュール構成のため sequences/ は生成しない）

---

## 10. 関連ドキュメント

- UR-004 仕様: `xddp/CR-001/03_change-requirements/CRS-CR-001.md`
- モジュール仕様: [todo-cli/todo/spec.md](../../todo-cli/todo/spec.md)
- 関連ユースケース（期限切れ識別）: [../identify-overdue-tasks/description.md](../identify-overdue-tasks/description.md)

---

## 11. 変更履歴

| バージョン | CR | 日付 | 変更内容 |
|---|---|---|---|
| 1.0.0 | CR-001 | 2026-06-14 | 初版作成（CRS UR-004 + SPO-CR-001 + CHD-CR-001 から生成） |
