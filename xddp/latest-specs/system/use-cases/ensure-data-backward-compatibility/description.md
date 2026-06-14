---
version: "1.0.0"
last-updated-cr: "CR-001"
last-verified-cr: "CR-001"
source: ai-inferred
related-modules:
  - todo-cli/todo
---

# ユースケース記述 — 既存タスクデータの後方互換性確保

**最終更新CR:** CR-001

---

## 1. 文書概要

| 項目 | 内容 |
|---|---|
| ユースケース名 | 既存タスクデータの後方互換性確保 |
| 関連UR | UR-005 |
| バージョン | 1.0.0 |

---

## 2. ユースケース概要

CR-001 適用後も、`due_date` フィールドを持たない既存の `tasks.json` を正常に読み込めることを保証する。
`Task` dataclass の `due_date=None` デフォルト値により、既存 JSON の `Task(**item)` アンパックが
`TypeError` を発生させることなく `due_date=None` としてフォールバックする。

---

## 3. アクター

| アクター | 説明 |
|---|---|
| CLIユーザー | CR-001 適用前から `todo` を使用しており、既存タスクデータが引き続き正常に動作することを期待するエンドユーザー（CRS UR-005 に明示アクターなし・CLIエントリポイントから推定補完） |

---

## 4. 事前条件

- CR-001 適用前に作成された `tasks.json` が存在すること（`due_date` フィールドなし）
- CR-001 適用後の `todo` CLI がインストールされていること

---

## 5. 事後条件

- 既存 JSON の読み込みが `TypeError` なく正常に完了する
- 既存タスクの `due_date` が `None` として扱われる（期限日なしタスクとして動作）
- `todo list` や `todo overdue` 等の全コマンドが既存タスクに対して正常動作する
- 既存 JSON ファイルへの自動変換・マイグレーションは行われない（コードフォールバック方式のみ）

---

## 6. 主フロー

1. CLIユーザーが任意の `todo` コマンドを実行する
2. `storage.load()` が `tasks.json` を読み込む
3. 各 JSON エントリに `due_date` キーが存在しない場合、`Task(**item)` アンパック時に `Task.due_date=None` デフォルト値が自動適用される
4. 全タスクが `due_date=None` として正常に `list[Task]` に変換される
5. 以後の処理（表示・フィルタ等）は `due_date=None` タスクとして正常動作する

---

## 7. 代替フロー

| 条件 | 処理 |
|---|---|
| 既存 JSON に `"due_date": null` が含まれる場合 | `Task(**item)` により `due_date=None` として正常読み込みされる。再保存時（`save()`）は `None` フィルタにより `due_date` キーが省略される |

---

## 8. 例外フロー

| 条件 | 処理 |
|---|---|
| ストレージファイル不在 | `load()` が空リストを返して正常終了する（エラーなし） |

---

## 9. 備考・制約

- 後方互換性の実現は `Task` dataclass の `due_date: Optional[str] = None` デフォルト値に依存する
- マイグレーションスクリプト不要・ADR-001 のコードフォールバック方式のみで実現する
- `storage.load()` 関数本体は変更なし。後方互換性は `Task` dataclass の変更のみで達成される（SP-005-001.001）
- CRS SP-005-001.001 備考の `task.get("due_date", None)` はあくまで実装例であり、CHD 設計では `Task(**item)` アンパック + `due_date=None` デフォルト値によるフォールバックを採用している（CHD §3.1・§5.2）
- 実装順序制約: `models.py` の変更を `storage.py` および `cli.py` より先行して実施すること
- 関連モジュール詳細: [todo-cli/todo/spec.md](../../todo-cli/todo/spec.md)
- （SPO §3 対象外・単一モジュール構成のため sequences/ は生成しない）

---

## 10. 関連ドキュメント

- UR-005 仕様: `xddp/CR-001/03_change-requirements/CRS-CR-001.md`
- モジュール仕様: [todo-cli/todo/spec.md](../../todo-cli/todo/spec.md)
- データ構造: [todo-cli/todo/structure.md](../../todo-cli/todo/structure.md)

---

## 11. 変更履歴

| バージョン | CR | 日付 | 変更内容 |
|---|---|---|---|
| 1.0.0 | CR-001 | 2026-06-14 | 初版作成（CRS UR-005 + SPO-CR-001 + CHD-CR-001 から生成） |
