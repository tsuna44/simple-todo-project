---
version: "1.0.0"
last-updated-cr: "CR-001"
last-verified-cr: "CR-001"
source: ai-inferred
related-modules:
  - todo-cli/todo
---

# ユースケース記述 — 日付単位での期限管理

**最終更新CR:** CR-001

---

## 1. 文書概要

| 項目 | 内容 |
|---|---|
| ユースケース名 | 日付単位での期限管理 |
| 関連UR | UR-006 |
| バージョン | 1.0.0 |

---

## 2. ユースケース概要

タスクの期限は時刻精度ではなく日付単位（YYYY-MM-DD 形式）で管理する。
`Task.due_date` フィールドは `Optional[str]` 型として YYYY-MM-DD 形式の文字列を保持し、
期限切れ判定は `datetime.date` 型への変換後に `< today` の日付比較で行う。

---

## 3. アクター

| アクター | 説明 |
|---|---|
| CLIユーザー | 期限日を日付精度で指定・管理するエンドユーザー（CRS UR-006 に明示アクターなし・CLIエントリポイントから推定補完） |

---

## 4. 事前条件

- `todo` CLI がインストールされていること
- 期限日は YYYY-MM-DD 形式（ISO 8601 日付形式）で入力されること

---

## 5. 事後条件

- 期限日が YYYY-MM-DD 形式の文字列として JSON に保存される（時刻情報なし）
- 期限切れ判定が日付単位で行われる（当日は期限切れとみなされない）
- `datetime.date.fromisoformat(t.due_date)` で型安全な日付比較が実行される

---

## 6. 主フロー

1. CLIユーザーが `todo add <タイトル> --due-date YYYY-MM-DD` を実行する
2. `_validate_due_date()` で YYYY-MM-DD 形式を検証する（`re.fullmatch(r"\d{4}-\d{2}-\d{2}", due_date)`）
3. `datetime.date.fromisoformat(due_date)` でカレンダー上の有効な日付であることを確認する
4. `Task` オブジェクト生成時に `due_date="YYYY-MM-DD"` 文字列フィールドとして設定する（`Task(id=new_id, title=title, due_date=due_date)`）。保存・比較時の型変換は cli.py 側で実施
5. 期限切れ判定時: `datetime.date.fromisoformat(t.due_date) < _get_today()` で日付型比較を実行する

---

## 7. 代替フロー

| 条件 | 処理 |
|---|---|
| `--due-date` 省略 | `due_date=None`（期限日なし）として保存する |

---

## 8. 例外フロー

| 条件 | エラーメッセージ | 処置 |
|---|---|---|
| 時刻情報を含む形式（例: `2026-06-15T12:00`） | `期限日は YYYY-MM-DD 形式で入力してください（例: 2026-06-15）` | 段階(1) パターンマッチ失敗・タスクを追加しない |

---

## 9. 備考・制約

- `Task.due_date` は `Optional[str]` 型（`datetime.date` 型ではない）。文字列として保存し、比較時のみ変換する（SP-006-001.001）
- Python の `datetime.date` 型比較は `YYYY-MM-DD` 形式の文字列での辞書順比較と等価だが、型安全のために必ず `fromisoformat()` で変換してから比較する
- `_get_today()` ヘルパーにより today 取得をモック可能にし、当日境界値テスト（SP-003-001.003）を確実に実施できる
- YYYY-MM-DD 形式の採用根拠: ISO 8601 日付形式（SP-006-001.001・SP-006-001.002）
- 関連モジュール詳細: [todo-cli/todo/spec.md](../../todo-cli/todo/spec.md)
- （SPO §3 対象外・単一モジュール構成のため sequences/ は生成しない）

---

## 10. 関連ドキュメント

- UR-006 仕様: `xddp/CR-001/03_change-requirements/CRS-CR-001.md`
- モジュール仕様: [todo-cli/todo/spec.md](../../todo-cli/todo/spec.md)
- データ構造: [todo-cli/todo/structure.md](../../todo-cli/todo/structure.md)

---

## 11. 変更履歴

| バージョン | CR | 日付 | 変更内容 |
|---|---|---|---|
| 1.0.0 | CR-001 | 2026-06-14 | 初版作成（CRS UR-006 + SPO-CR-001 + CHD-CR-001 から生成） |
