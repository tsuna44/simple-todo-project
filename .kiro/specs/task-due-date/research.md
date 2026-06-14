# Research & Design Decisions: task-due-date

## Summary
- **Feature**: `task-due-date`
- **Discovery Scope**: Extension（既存 CLI システムへの機能追加）
- **Key Findings**:
  - Python dataclass のデフォルト値 (`due_date: str | None = None`) により、既存 JSON データの backward compatibility が自動的に確保される
  - Python stdlib `datetime.date.fromisoformat()` で日付パース・比較が完結し、外部ライブラリ不要
  - OVERDUE 判定を `_is_overdue(task, today)` に集約することで、`list` と `overdue` コマンド間の判定基準一貫性を保証できる

---

## Research Log

### 後方互換性の実現方法

- **Context**: `due_date` フィールドを持たない既存 JSON データを壊さずに新フィールドを追加する必要がある
- **Findings**:
  - 既存 `storage.py` は `Task(**item)` でデシリアライズする
  - Python dataclass はデフォルト値を持つフィールドを `**kwargs` から省略した場合にデフォルトを使用する
  - `due_date: str | None = None` とすれば、`{"id": 1, "title": "old"}` のような既存データも `Task(id=1, title="old", done=False, due_date=None)` として読み込める
- **Implications**: `storage.py` への変更は一切不要。自動マイグレーションも不要。

### 日付バリデーション

- **Context**: ユーザーが `--due` オプションに YYYY-MM-DD 以外の値を渡した場合にエラーにする必要がある
- **Findings**:
  - `datetime.date.fromisoformat()` は Python 3.7+ で YYYY-MM-DD フォーマットのみ受け付ける（スラッシュ区切りやその他形式は `ValueError`）
  - Click には built-in の `Date` 型はなく、`DateTime` 型のみ存在する
  - 最もシンプルな実装は string オプションとして受け取り、callback で `fromisoformat` によるバリデーションを行うこと
- **Implications**: 外部ライブラリや Click の型拡張は不要。`fromisoformat` + `click.BadParameter` で十分。

### `_is_overdue` の配置場所

- **Context**: OVERDUE 判定ロジックを `list` と `overdue` の両コマンドで共用する必要がある
- **Findings**:
  - 既存コードベースにはサービス層がない。`cli.py` がロジックとコマンドを担当している
  - モデル (`models.py`) にメソッドを追加することも可能だが、現在のコードベースのスタイル（dataclass にはフィールドのみ）から外れる
  - `cli.py` 内のプライベートヘルパー関数が最もシンプルで既存パターンに沿っている
- **Implications**: `_is_overdue` を `cli.py` のプライベート関数として定義。今後サービス層が追加された場合は移動を検討。

---

## Architecture Pattern Evaluation

| Option | Description | Strengths | Risks / Limitations |
|--------|-------------|-----------|---------------------|
| 既存3層維持（採用） | CLI + Model + Storage 構成を変更せず拡張 | シンプル、既存パターン踏襲、変更量最小 | ロジックが cli.py に集まりすぎるリスク（現時点では問題なし） |
| サービス層追加 | `todo/service.py` を新設してロジックを移す | 責務分離が明確になる | オーバーエンジニアリング。現スコープには不要 |

---

## Design Decisions

### Decision: `due_date` を文字列で保持する

- **Context**: Task dataclass に期限日を追加する際の型選択
- **Alternatives Considered**:
  1. `datetime.date` オブジェクト — Python ネイティブで型安全
  2. `str | None` (YYYY-MM-DD) — JSON と相互変換が簡単
- **Selected Approach**: `str | None = None`
- **Rationale**: 既存の `vars(t)` → JSON シリアライズパターンを踏襲。`datetime.date` は JSON に直接シリアライズできないため、追加の変換コードが必要になる。文字列保持なら `storage.py` 変更不要。
- **Trade-offs**: 型安全性は若干下がるが、`_is_overdue` 内で `fromisoformat` により比較時に型変換して補完する
- **Follow-up**: 将来的に時刻管理が必要になった場合は型を変更しストレージ層に変換ロジックを追加する

### Decision: OVERDUE 判定条件（`< today`）

- **Context**: 本日が期限のタスクを「期限切れ」とするか「猶予あり」とするか
- **Alternatives Considered**:
  1. `due_date < today` — 本日は猶予あり
  2. `due_date <= today` — 本日も期限切れ
- **Selected Approach**: `due_date < today`（本日は猶予あり）
- **Rationale**: ユーザーが確認・回答した仕様（本日は猶予あり）
- **Trade-offs**: なし（ユーザー確定要件）

### Decision: Synthesis — `_is_overdue` の DRY 集約

- **Context**: `list` と `overdue` の両コマンドで OVERDUE 判定が必要
- **Selected Approach**: `_is_overdue(task: Task, today: date) -> bool` をプライベートヘルパーとして定義し、両コマンドから参照
- **Rationale**: 判定ロジックを一箇所に集約することで、将来 OVERDUE の条件が変わった際の変更箇所を最小化する
- **Trade-offs**: `cli.py` にロジックが残る。規模が大きくなった場合はサービス層への移動を検討

---

## Risks & Mitigations

- `due_date` 文字列の形式不正（保存後のデータ破損）— `add` 時に `fromisoformat` でバリデーションし、不正値の保存を防止
- `_is_overdue` 内の `fromisoformat` 失敗 — `add` バリデーションが通過したデータのみ保存されるため、保存済みデータで `fromisoformat` が失敗するケースは想定しない
- 既存テストへの影響 — 期限日なしタスクの `list` 出力形式は変更しないため、既存テストへの影響なし（確認済み）
