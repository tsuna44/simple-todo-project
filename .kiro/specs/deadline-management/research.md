# Research & Design Decisions: deadline-management

## Summary
- **Feature**: `deadline-management`
- **Discovery Scope**: Extension（既存 CLI の拡張）
- **Key Findings**:
  - 新規外部依存は不要。Python 標準ライブラリ `datetime.date` で全要件を満たせる。
  - `vars(t)` による既存シリアライズは `date` 型を JSON に変換できないため、専用シリアライザ関数に置き換える必要がある。
  - `is_overdue()` ロジックは `list` と `overdue` コマンドで共通するため、Task モデルに一元化することで重複を排除できる。

## Research Log

### Task モデルへの date 型追加と JSON 互換性

- **Context**: `storage.py` が `vars(t)` で Task を辞書化して `json.dump` に渡している。`date` 型はデフォルトで JSON シリアライズ不可。
- **Sources Consulted**: Python 公式ドキュメント（json モジュール、dataclasses モジュール）
- **Findings**:
  - `json.dump` はデフォルトで `datetime.date` を処理できず `TypeError` になる
  - `date.isoformat()` で `"YYYY-MM-DD"` 文字列に変換し、`date.fromisoformat()` で復元できる
  - `Task(**item)` による既存デシリアライズは `due_date` キーなし旧データに対してはデフォルト値（`None`）で補完されるため後方互換性がある（ただし `due_date` が文字列の場合は型変換が必要）
- **Implications**: `vars(t)` を廃止し `_task_to_dict()` / `_dict_to_task()` 専用関数を実装する

### 期限切れ判定ロジックの配置

- **Context**: `list` コマンドと `overdue` コマンドの両方で「未完了かつ due_date < today」を判定する必要がある
- **Findings**:
  - CLI 層に判定ロジックを重複して書くと変更時にバグが生じやすい
  - Task モデルにメソッド `is_overdue()` を持たせることで単一責任を維持できる
- **Implications**: `Task.is_overdue(today: date | None = None) -> bool` を実装。`today` パラメータでテスト時の日付注入を可能にする

### 過去日付バリデーションの配置

- **Context**: REQ 1.3 により、過去日付は `add` コマンドで拒否する必要がある
- **Findings**:
  - バリデーションを Task コンストラクタに持ち込むと、ストレージからロードする際にも実行されてしまい、期限切れタスクのロードが失敗するリスクがある
  - CLI 境界（add コマンド内）でのみバリデーションを行うことで、Task 本体は純粋なデータモデルを維持できる
- **Implications**: バリデーションは `add` コマンド内に局所化する

## Architecture Pattern Evaluation

| Option | Description | Strengths | Risks / Limitations | 採否 |
|--------|-------------|-----------|---------------------|------|
| Task メソッドとして is_overdue を定義 | Task モデル内に期限切れ判定を持たせる | 単一責任、テスタビリティ高 | なし | ✅ 採用 |
| CLI 層に期限切れ判定を分散 | 各コマンドに判定ロジックを記述 | シンプル | 重複コード、変更時にバグリスク | ❌ |
| DomainService 層を新設 | 判定専用クラスを作成 | 拡張性 | 本仕様には過剰な抽象化 | ❌ |

## Design Decisions

### Decision: date 型の内部表現とシリアライズ境界

- **Context**: Task に `due_date` フィールドを追加する際、内部で `str` か `date` かを選択する必要がある
- **Alternatives Considered**:
  1. `str` として保持 — シリアライズ不要だが、比較演算や型安全性が低下
  2. `datetime.date` として保持 — 型安全・比較演算が自然。シリアライズは Storage 層で実施
- **Selected Approach**: `datetime.date` 型で保持し、Storage 層でシリアライズ/デシリアライズを担当
- **Rationale**: 期限切れ判定（`due_date < date.today()`）が自然な型演算で記述できる。型安全性が高い。
- **Trade-offs**: Storage 層にシリアライザの実装が必要（軽微なコスト）
- **Follow-up**: `_task_to_dict` / `_dict_to_task` の実装と既存テストの確認

### Decision: `vars(t)` の廃止

- **Context**: 既存の `save()` は `vars(t)` でシリアライズしているが、`date` 型を含む Task では `json.dump` が失敗する
- **Alternatives Considered**:
  1. `json.dump` に `default` 引数を追加して `date` を変換 — シリアライズロジックが分散する
  2. 専用の `_task_to_dict()` 関数を実装 — シリアライズ責任を一元化できる
- **Selected Approach**: `_task_to_dict()` / `_dict_to_task()` を実装し `vars(t)` / `Task(**item)` を置き換え
- **Rationale**: シリアライズロジックが Storage 層に集約され、将来のフィールド追加にも対応しやすい

## Risks & Mitigations

- `date.fromisoformat()` は Python 3.7+。Python 3.14 環境では問題なし。
- `due_date` キーを持たない既存 JSON データのロード → `data.get("due_date")` で `None` 補完済み
- テストでの日付依存 → `Task.is_overdue(today=...)` で任意日付を注入して対応

## References

- [Python datetime.date](https://docs.python.org/ja/3/library/datetime.html#datetime.date) — date 型・isoformat/fromisoformat
- [Python dataclasses](https://docs.python.org/ja/3/library/dataclasses.html) — dataclass フィールドのデフォルト値
- [Click documentation](https://click.palletsprojects.com/) — オプション定義・ClickException
