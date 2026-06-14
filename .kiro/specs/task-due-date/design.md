# Design Document: task-due-date

## Overview

todo-cli のタスク管理に期限日機能を追加する。CLIユーザーはタスク追加時に期限日を指定でき、一覧表示時に期限日と期限切れ状態を確認できる。また `overdue` サブコマンドで期限切れタスクのみを絞り込める。

**Purpose**: タスクの優先度管理を改善するため、期限日の設定・表示・期限切れ識別機能を todo-cli に追加する。  
**Users**: ターミナルで todo-cli を利用する個人ユーザー。  
**Impact**: `Task` モデルへの `due_date` フィールド追加、`add`/`list` コマンドの拡張、新規 `overdue` コマンドの追加。

### Goals
- タスクへの期限日（YYYY-MM-DD）設定のサポート
- 一覧表示での期限日と [OVERDUE] マーカーの表示
- 期限切れタスクの絞り込みコマンドの提供
- 既存タスクデータとの後方互換性の維持（マイグレーション不要）

### Non-Goals
- 期限日によるソート
- 期限前の通知・リマインダー
- 繰り返しタスク
- 時刻レベルの期限管理（日付単位のみ）

---

## Boundary Commitments

### This Spec Owns
- `Task` モデルの `due_date` フィールド定義（`str | None`）
- `add` コマンドの `--due` オプション（YYYY-MM-DD バリデーション含む）
- `list` コマンドの期限日表示と [OVERDUE] マーカー表示
- `overdue` サブコマンドの定義・出力
- OVERDUE 判定ロジック（`due_date < today` かつ `done == False`）

### Out of Boundary
- ストレージ層の変更（`storage.py` は変更不要）
- 既存 JSON の自動マイグレーション処理（後方互換性は dataclass デフォルト値で自動解決）
- 期限切れタスクのソート順制御
- 通知・リマインダーのスケジューリング

### Allowed Dependencies
- Python 標準ライブラリ: `datetime.date`
- 既存依存: `click` (>=8.0)
- 既存モジュール: `todo.models.Task`、`todo.storage.load/save`

### Revalidation Triggers
- `Task.due_date` の型定義を変更した場合、`storage.py` の load/save 動作を再検証すること
- OVERDUE 判定条件（today との比較基準）を変更した場合、`list` と `overdue` の両コマンドを再検証すること

---

## Architecture

### Existing Architecture Analysis

現在の todo-cli は CLI → Models → Storage の3層構成。`cli.py` がコマンドとロジックを担当し、`models.py` はデータ構造のみ、`storage.py` は `vars(t)` / `Task(**item)` で JSON を読み書きする。

### Architecture Pattern & Boundary Map

既存3層アーキテクチャを踏襲。新しい層は追加しない。OVERDUE 判定ロジックは `cli.py` 内のプライベートヘルパー関数 `_is_overdue` として配置し、`list` と `overdue` の両コマンドから共用する。

```mermaid
graph TD
    AddCmd[add command]
    ListCmd[list command]
    OverdueCmd[overdue command]
    IsOverdue[_is_overdue helper]
    Task[Task dataclass]
    Storage[JSON storage]

    AddCmd --> Task
    AddCmd --> Storage
    ListCmd --> IsOverdue
    ListCmd --> Storage
    OverdueCmd --> IsOverdue
    OverdueCmd --> Storage
    IsOverdue --> Task
```

**Key Decisions**:
- `_is_overdue` を `list` と `overdue` で共用することで OVERDUE 判定基準の一貫性を保証
- `storage.py` は変更なし（`vars(task)` が新フィールドを自動シリアライズ、`Task(**item)` がデフォルト値で backward compat を確保）

### Technology Stack

| Layer | Choice / Version | Role in Feature | Notes |
|-------|------------------|-----------------|-------|
| CLI | click 8.0+ | `--due` option、`overdue` command | 既存使用 |
| Data | Python dataclasses | `Task.due_date` フィールド追加 | 既存使用 |
| Storage | JSON (stdlib) | due_date の自動シリアライズ | 変更不要 |
| Date | `datetime.date` (stdlib) | 日付パース・比較 | 新規使用、外部ライブラリ不要 |

---

## File Structure Plan

### Modified Files
- `todo-cli/todo/models.py` — `Task` dataclass に `due_date: str | None = None` フィールドを追加
- `todo-cli/todo/cli.py` — `add` に `--due` オプション追加、`list_tasks` に期限日表示・OVERDUE マーカー追加、`_is_overdue` ヘルパー追加、`overdue` コマンド追加
- `todo-cli/tests/test_cli.py` — Requirement 1〜5 の統合テストを追加

### Unchanged Files
- `todo-cli/todo/storage.py` — 変更不要（`vars(t)` / `Task(**item)` が新フィールドを自動処理）
- `todo-cli/todo/__init__.py` — 変更不要

---

## Requirements Traceability

| Requirement | Summary | Components | Flows |
|-------------|---------|------------|-------|
| 1.1 | `--due` 付き add でタスク保存 | `add` command, `Task.due_date` | add → Task → storage |
| 1.2 | `--due` なし add で既存動作維持 | `add` command | — |
| 1.3 | 不正日付フォーマットでエラー | `add` command（date validator） | — |
| 2.1 | list で期限日表示 | `list_tasks` command | — |
| 2.2 | list で期限日なしタスクの形式維持 | `list_tasks` command | — |
| 3.1 | 期限切れタスクに [OVERDUE] 表示 | `list_tasks`, `_is_overdue` | — |
| 3.2 | 完了済みタスクは OVERDUE 表示なし | `_is_overdue` | — |
| 3.3 | 本日期限は OVERDUE 表示なし | `_is_overdue` | — |
| 4.1 | overdue コマンドで期限切れタスクのみ表示 | `overdue` command, `_is_overdue` | — |
| 4.2 | 期限切れなしで "No overdue tasks." | `overdue` command | — |
| 5.1 | due_date なし既存データ読み込みエラーなし | `Task.due_date` (default=None) | — |
| 5.2 | due_date なし既存タスクの表示形式維持 | `list_tasks` command | — |

---

## Components and Interfaces

| Component | Domain/Layer | Intent | Req Coverage | Key Dependencies |
|-----------|--------------|--------|--------------|-----------------|
| `Task` dataclass | Model | `due_date` フィールド追加 | 1.1, 1.2, 5.1 | — |
| `add` command | CLI | `--due` オプション + バリデーション | 1.1, 1.2, 1.3 | Task, storage |
| `_is_overdue` helper | CLI | OVERDUE 判定ロジック集約 | 3.1, 3.2, 3.3, 4.1 | Task, datetime.date |
| `list_tasks` command | CLI | 期限日・OVERDUE マーカー表示 | 2.1, 2.2, 3.1, 3.2, 3.3, 5.2 | `_is_overdue`, storage |
| `overdue` command | CLI | 期限切れタスク絞り込み | 4.1, 4.2 | `_is_overdue`, storage |

### Model Layer

#### `Task` dataclass (`todo/models.py`)

| Field | Detail |
|-------|--------|
| Intent | `due_date` フィールドを追加して期限日を任意属性として保持する |
| Requirements | 1.1, 1.2, 5.1 |

**Responsibilities & Constraints**
- `due_date: str | None = None` を追加（YYYY-MM-DD 文字列または `None`）
- デフォルト `None` により `Task(**item)` での逆シリアライズ時に `due_date` キーがない既存データを自動サポート（5.1）

**Contracts**: State [x]

##### State Management
- State model: `due_date` は `str | None` — YYYY-MM-DD 文字列またはデータなし (`None`)
- Persistence: `vars(task)` でそのまま JSON シリアライズ、`Task(**item)` で逆シリアライズ（storage.py 変更不要）

### CLI Layer

#### `_is_overdue` helper (`todo/cli.py`)

| Field | Detail |
|-------|--------|
| Intent | OVERDUE 判定ロジックを集約し、`list` と `overdue` コマンドで共用する |
| Requirements | 3.1, 3.2, 3.3, 4.1 |

**Responsibilities & Constraints**
- 判定条件: `task.due_date is not None` かつ `not task.done` かつ `date.fromisoformat(task.due_date) < today`
- `today: date` を引数で受け取る（テスト時に差し替え可能な純粋関数）
- `due_date` が `None` のタスクは常に `False` を返す

**Contracts**: Service [x]

##### Service Interface
```python
from datetime import date

def _is_overdue(task: Task, today: date) -> bool:
    if task.due_date is None or task.done:
        return False
    return date.fromisoformat(task.due_date) < today
```
- Preconditions: `task.due_date` が `None` でない場合、YYYY-MM-DD 形式の文字列であること（`add` コマンドのバリデーションで保証）
- Postconditions: 副作用なし（純粋関数）
- Invariants: `due_date == today` → `False`（本日は猶予あり）

#### `add` command extension (`todo/cli.py`)

| Field | Detail |
|-------|--------|
| Intent | `--due` オプションを追加し、期限日付きタスクを保存できるようにする |
| Requirements | 1.1, 1.2, 1.3 |

**Contracts**: Service [x]

##### Service Interface
```python
@cli.command()
@click.argument("title")
@click.option("--due", default=None, metavar="YYYY-MM-DD", help="期限日（YYYY-MM-DD）")
def add(title: str, due: str | None) -> None: ...
```

**Implementation Notes**
- Validation: `due` が指定された場合、`datetime.date.fromisoformat(due)` で形式チェック。`ValueError` 時は `click.BadParameter` を raise してエラーメッセージを表示
- Integration: `Task(id=new_id, title=title, due_date=due)` で生成
- Risks: `fromisoformat` は Python 3.7+ で YYYY-MM-DD のみ受け付ける（スラッシュ区切り等は不正として検出される）

#### `list_tasks` command extension (`todo/cli.py`)

| Field | Detail |
|-------|--------|
| Intent | 期限日と [OVERDUE] マーカーを表示するように `list` コマンドを拡張する |
| Requirements | 2.1, 2.2, 3.1, 3.2, 3.3, 5.2 |

**Contracts**: Service [x]

##### 出力フォーマット
| 状態 | フォーマット |
|------|------------|
| 期限日なし | `[{status}] {id}: {title}` （既存形式、変更なし） |
| 期限日あり・期限内 | `[{status}] {id}: {title}  due: {due_date}` |
| 期限日あり・期限切れ | `[{status}] {id}: {title}  due: {due_date} [OVERDUE]` |

**Implementation Notes**
- `today = date.today()` をコマンド実行時に一度だけ取得して全タスクの判定に使用
- 既存テスト（`"[ ] 1:"` パターン検索）への影響なし（期限日なしタスクの形式は変更しない）

#### `overdue` command (`todo/cli.py`)

| Field | Detail |
|-------|--------|
| Intent | 期限切れタスクのみを絞り込んで表示する新規サブコマンド |
| Requirements | 4.1, 4.2 |

**Contracts**: Service [x]

##### 出力フォーマット
`list` コマンドと同一フォーマット（期限切れタスクのみ）

**Implementation Notes**
- `overdue_tasks = [t for t in tasks if _is_overdue(t, today)]` でフィルタリング
- 空の場合: `"No overdue tasks."` を表示

---

## Data Models

### Domain Model

```
Task（変更後）
├── id: int           (識別子、変更なし)
├── title: str        (タスク名、変更なし)
├── done: bool        (完了フラグ、変更なし)
└── due_date: str | None  ← NEW（YYYY-MM-DD または None）
```

### Logical Data Model

| Field | Type | Nullable | Default | Description |
|-------|------|----------|---------|-------------|
| id | int | No | — | 自動採番の識別子 |
| title | str | No | — | タスクタイトル |
| done | bool | No | False | 完了フラグ |
| due_date | str | Yes | None | 期限日 YYYY-MM-DD |

### Migration Strategy

**自動後方互換性**: `due_date: str | None = None` のデフォルト値により、既存 JSON の手動マイグレーション不要。`Task(**item)` が `due_date` キーがない場合に `None` を使用する。

```json
// 既存データ（due_date なし）— そのまま動作する
{"id": 1, "title": "Old task", "done": false}

// 新規タスク（due_date あり）
{"id": 2, "title": "New task", "done": false, "due_date": "2026-07-01"}
```

---

## Error Handling

### Error Strategy

入力バリデーション（Fail Fast）: `--due` オプションの不正フォーマットを `add` 実行時に即検出し、`click.BadParameter` でエラー表示。

### Error Categories and Responses

| エラー種別 | 条件 | レスポンス |
|-----------|------|-----------|
| 不正日付フォーマット | `--due` が YYYY-MM-DD 以外 | `Error: Invalid value for '--due': 'XXXX' は有効な日付ではありません。YYYY-MM-DD 形式で入力してください。` |

---

## Testing Strategy

既存のテストパターン（`CliRunner` + `monkeypatch` による `TODO_STORAGE` 差し替え）を踏襲。

### Integration Tests（`tests/test_cli.py` に追加）

**Requirement 1 — 期限日の設定:**
1. `todo add "task" --due 2026-07-01` でタスク保存後、`list` に `due: 2026-07-01` が表示される（1.1）
2. `todo add "task"` で期限日なしタスクが保存され、`list` の形式が変わらない（1.2）
3. `todo add "task" --due "2026/07/01"` で `exit_code != 0` かつエラーメッセージが表示される（1.3）

**Requirement 2 — 期限日の表示:**
4. `todo list` で due_date ありタスクに `due: YYYY-MM-DD` が表示される（2.1）
5. `todo list` で due_date なしタスクの出力形式が変わらない（2.2）

**Requirement 3 — OVERDUE 表示:**
6. `datetime.date.today` を monkeypatch で固定し、昨日が期限の未完了タスクに `[OVERDUE]` が表示される（3.1）
7. 昨日が期限の完了済みタスクに `[OVERDUE]` が表示されない（3.2）
8. 本日が期限の未完了タスクに `[OVERDUE]` が表示されない（3.3）

**Requirement 4 — overdue コマンド:**
9. `todo overdue` で期限切れタスクのみが表示され、期限内タスクは表示されない（4.1）
10. `todo overdue` で期限切れなし時に `"No overdue tasks."` が表示される（4.2）

**Requirement 5 — 後方互換性:**
11. `due_date` フィールドなしの JSON を `TODO_STORAGE` に直接配置し、`todo list` が正常に動作する（5.1, 5.2）
