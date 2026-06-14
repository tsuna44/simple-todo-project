---
version: "1.0.0"
last-updated-cr: "CR-001"
last-verified-cr: "CR-001"
source: ai-inferred
related-modules:
  - todo-cli/todo
---

# ユースケース記述 — タスクへの期限日設定

**最終更新CR:** CR-001

---

## 1. 文書概要

| 項目 | 内容 |
|---|---|
| ユースケース名 | タスクへの期限日設定 |
| 関連UR | UR-001 |
| バージョン | 1.0.0 |

---

## 2. ユースケース概要

CLIユーザーがタスクを追加する際に `--due-date YYYY-MM-DD` オプションで期限日を任意に設定できる。
設定した期限日は JSON ファイルに保存され、以後の一覧表示・期限切れ判定に利用される。
`--due-date` を省略した場合は期限日なしとしてタスクが追加される。

---

## 3. アクター

| アクター | 説明 |
|---|---|
| CLIユーザー | `todo add` コマンドを実行するエンドユーザー（CRS UR-001 に明示アクターなし・CLIエントリポイントから推定補完） |

---

## 4. 事前条件

- `todo` CLI がインストールされていること
- ストレージファイル（`tasks.json`）へのアクセス権があること（不在時は空ファイルとして扱われる）

---

## 5. 事後条件

- 期限日付きタスクが JSON ファイルに保存される（`"due_date": "YYYY-MM-DD"` フィールドあり）
- `--due-date` 省略時は期限日なしタスクが保存される（`due_date` キーを JSON に出力しない）
- 標準出力に `Added: [{id}] {title}` が出力される

---

## 6. 主フロー

1. CLIユーザーが `todo add <タイトル> --due-date YYYY-MM-DD` を実行する
2. `due_date is not None` の場合のみ CLI が `_validate_due_date(due_date)` を呼び出す（段階1：パターンマッチ、段階2：カレンダー存在確認、段階3：過去日付拒否）
3. バリデーション通過後、`storage.load()` でタスクリストを読み込む
4. `Task(id=new_id, title=title, due_date=due_date)` を生成してリストに追加する
5. `storage.save(tasks)` でリストを JSON に書き込む（`None` フィールドは省略）
6. `click.echo(f"Added: [{new_id}] {title}")` を標準出力に出力する

---

## 7. 代替フロー

| 条件 | 処理 |
|---|---|
| `--due-date` 省略 | `_validate_due_date()` を呼び出さず、`due_date=None` でタスクを保存する（JSON に `due_date` キーは含まれない） |

---

## 8. 例外フロー

| 条件 | 実際の出力（標準エラー出力） | 処置 |
|---|---|---|
| 入力が YYYY-MM-DD 形式でない（例: `2026/06/15`） | `Error: 期限日は YYYY-MM-DD 形式で入力してください（例: 2026-06-15）` | タスクを追加せず終了 |
| 存在しない日付（例: `2026-02-30`） | `Error: 期限日は YYYY-MM-DD 形式で入力してください（例: 2026-06-15）` | タスクを追加せず終了 |
| 過去の日付（例: `2024-01-01`） | `Error: 期限日には本日以降の日付を入力してください（例: 2026-06-15）` | タスクを追加せず終了 |
| 空文字列（`--due-date ""`） | `Error: 期限日は YYYY-MM-DD 形式で入力してください（例: 2026-06-15）` | タスクを追加せず終了 |

---

## 9. 備考・制約

- 当日の日付は有効な期限日として受け付ける（`parsed < _get_today()` の境界値仕様・SP-003-001.003）
- バリデーション失敗時は `load()` を呼び出さない（バリデーションをストレージアクセスより前に実行）
- エラーメッセージは Click 標準の `Error: {message}` 形式で標準エラー出力に出力される
- 関連モジュール詳細: [todo-cli/todo/spec.md](../../todo-cli/todo/spec.md)
- （SPO §3 対象外・単一モジュール構成のため sequences/ は生成しない）

---

## 10. 関連ドキュメント

- UR-001 仕様: `xddp/CR-001/03_change-requirements/CRS-CR-001.md`
- モジュール仕様: [todo-cli/todo/spec.md](../../todo-cli/todo/spec.md)
- インタフェース詳細: [todo-cli/todo/structure.md](../../todo-cli/todo/structure.md)

---

## 11. 変更履歴

| バージョン | CR | 日付 | 変更内容 |
|---|---|---|---|
| 1.0.0 | CR-001 | 2026-06-14 | 初版作成（CRS UR-001 + SPO-CR-001 + CHD-CR-001 から生成） |
