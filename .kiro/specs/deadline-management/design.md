# Design Document: deadline-management

## Overview

todo-cli に期限日管理機能を追加することで、利用者がタスクの優先順位を判断しやすくする。本機能はタスクへの期限日設定・保存・表示・期限切れ識別・専用一覧コマンドを提供し、既存タスクデータとの後方互換性を維持する。

**Purpose**: 利用者が期限を意識してタスクを管理できる環境を提供する。
**Users**: todo-cli 利用者は期限付きタスクの管理・確認・期限切れ優先対応に本機能を使用する。
**Impact**: 既存の Task モデル・storage 層・CLI コマンドを拡張し、新コマンド `overdue` を追加する。

### Goals
- タスクへの YYYY-MM-DD 形式の期限日設定と永続化
- `todo list` での期限日・期限切れ状態の視覚的表示
- `todo overdue` による期限切れタスクの専用一覧表示
- 既存 JSON データとの後方互換（due_date 未設定タスクの継続利用）

### Non-Goals
- 時刻・タイムゾーン管理
- 通知・リマインダー機能
- カレンダー連携
- 期限順ソート・高度なフィルタリング
- 優先度の自動算出

## Boundary Commitments

### This Spec Owns
- `Task` データクラスへの `due_date` フィールドの追加
- `is_overdue()` 期限切れ判定ロジック（Task メソッドとして定義）
- Storage 層の日付シリアライズ/デシリアライズ（ISO 文字列 ↔ `date` 型）と後方互換処理
- CLI 入力バリデーション（日付形式チェック・過去日付拒否）
- `list` コマンドの表示フォーマット拡張（期限日・OVERDUE マーカー）
- `overdue` サブコマンドの追加

### Out of Boundary
- 期限日に基づく自動ソート・優先度計算
- 期限到来時の通知・外部連携
- `done`/`delete` コマンドの動作変更
- ユーザー設定・設定ファイル管理

### Allowed Dependencies
- Python 標準ライブラリ: `datetime` モジュール（`date`, `date.today()`, `date.fromisoformat()`）
- Click: 既存 CLI フレームワーク（バージョン変更なし）
- 既存の `models.py`, `storage.py`, `cli.py` の拡張（新規ファイル不要）

### Revalidation Triggers
- `Task` データクラスのフィールド変更（`due_date` キー名・型の変更）
- JSON ストレージの Key 名変更（`due_date` キー）
- 期限切れ判定ロジックの変更（`is_overdue` の境界条件）
- CLI オプション名の変更（`--due-date`）

## Architecture

### Existing Architecture Analysis

現在の todo-cli はシンプルな3層構造：

- **cli.py**: Click デコレータでコマンドを定義。`load()`/`save()` を呼び出す。
- **models.py**: `Task` dataclass（id, title, done）。ビジネスロジックなし。
- **storage.py**: `~/.todo-cli/tasks.json` へ JSON 保存。`vars(t)` でシリアライズ、`Task(**item)` でデシリアライズ。

**拡張上の制約**:
- `vars(t)` はすべてのフィールドを辞書化するため、`date` 型を追加すると `json.dump` が失敗する → カスタムシリアライザが必要
- 旧データ（`due_date` キーなし）は `data.get("due_date")` → `None` で補完する

### Architecture Pattern & Boundary Map

```mermaid
graph TB
    CLI["CLI Layer\ncli.py"]
    Domain["Domain Layer\nmodels.py"]
    Storage["Storage Layer\nstorage.py"]
    JSON["JSON File\ntasks.json"]

    CLI -->|"Task インスタンス参照"| Domain
    CLI -->|"load / save"| Storage
    Storage -->|"シリアライズ / デシリアライズ"| Domain
    Storage -->|"読み書き"| JSON
```

依存方向: CLI → Domain ← Storage → JSON（Domain は他レイヤーに依存しない）

### Technology Stack

| Layer | Choice / Version | Role in Feature | Notes |
|-------|------------------|-----------------|-------|
| CLI | Click（既存） | --due-date オプション・overdue コマンド追加 | バージョン変更なし |
| Domain | Python dataclass + datetime.date（標準ライブラリ） | due_date フィールド・is_overdue() 判定 | 新規外部依存なし |
| Storage | json（標準ライブラリ）+ カスタムシリアライザ | date ↔ ISO 文字列変換・後方互換 | vars(t) を廃止し専用関数へ |

## File Structure Plan

### Modified Files

```
todo-cli/
├── todo/
│   ├── models.py      # due_date フィールド追加・is_overdue() メソッド追加
│   ├── storage.py     # _task_to_dict() / _dict_to_task() 追加、load/save 更新
│   └── cli.py         # add に --due-date オプション追加・list 表示更新・overdue コマンド追加
└── tests/
    └── test_cli.py    # 期限日・期限切れ・overdue コマンドのテスト追加
```

新規ファイルは不要。

## System Flows

```mermaid
sequenceDiagram
    participant User
    participant CLI as cli.py
    participant Domain as models.py
    participant Storage as storage.py

    User->>CLI: todo add "タスク" --due-date 2026-06-30
    CLI->>CLI: 日付バリデーション（形式 + 過去日チェック）
    CLI->>Domain: Task(id, title, due_date=date(2026,6,30))
    CLI->>Storage: save(tasks)
    Storage->>Storage: _task_to_dict() - due_date.isoformat()

    User->>CLI: todo list
    CLI->>Storage: load()
    Storage->>Storage: _dict_to_task() - date.fromisoformat() or None
    Storage->>Domain: Task インスタンス返却
    CLI->>Domain: t.is_overdue()
    CLI->>User: "[OVERDUE] [ ] 1: タスク (due: 2026-06-15)"
```

## Requirements Traceability

| Requirement | Summary | Component | Interface / Method |
|-------------|---------|-----------|-------------------|
| 1.1 | 期限日付きタスク作成 | CLI add, Task.due_date | add --due-date → Task(due_date=date) |
| 1.2 | 無効日付エラー | CLI add バリデーション | date.fromisoformat() + ClickException |
| 1.3 | 過去日付エラー | CLI add バリデーション | due_date < date.today() → ClickException |
| 1.4 | 期限日なし許容 | CLI add, Task.due_date=None | --due-date optional (default None) |
| 2.1 | list に due: YYYY-MM-DD 表示 | CLI list_tasks | t.due_date.isoformat() |
| 2.2 | 期限なしタスクは due 非表示 | CLI list_tasks | if t.due_date is None |
| 2.3 | 完了状態・期限日を同一行表示 | CLI list_tasks | status + overdue + due_date を1行に結合 |
| 3.1 | OVERDUE マーカー表示 | CLI list_tasks, Task.is_overdue() | "[OVERDUE] " prefix |
| 3.2 | 当日は期限切れ扱いなし | Task.is_overdue() | due_date < today (not <=) |
| 3.3 | 完了タスクは期限切れ表示なし | Task.is_overdue() | done=True → is_overdue()=False |
| 4.1 | overdue コマンドで期限切れのみ一覧 | CLI overdue | filter(t.is_overdue()) |
| 4.2 | 期限切れなし時メッセージ表示 | CLI overdue | if not overdue_tasks: echo(...) |
| 5.1 | due_date なし旧データのロード | Storage _dict_to_task | data.get("due_date") → None |
| 5.2 | 期限日の保存・再表示一致 | Storage _task_to_dict, _dict_to_task | isoformat() ↔ fromisoformat() |

## Components and Interfaces

### コンポーネントサマリー

| Component | Layer | Intent | Requirements | Key Dependencies |
|-----------|-------|--------|-------------|-----------------|
| Task | Domain | 期限日保持・期限切れ判定 | 1.1, 1.4, 2.1-2.3, 3.1-3.3 | datetime.date (P0) |
| Storage | Storage | 日付シリアライズ・後方互換ロード | 5.1, 5.2 | Task (P0), json (P0) |
| CLI add | CLI | 期限日入力・バリデーション | 1.1-1.4 | Task (P0), Storage (P0) |
| CLI list_tasks | CLI | 期限日・OVERDUEマーカー表示 | 2.1-2.3, 3.1-3.3 | Task (P0), Storage (P0) |
| CLI overdue | CLI | 期限切れタスク専用一覧 | 4.1-4.2 | Task (P0), Storage (P0) |

### Domain Layer

#### Task

| Field | Detail |
|-------|--------|
| Intent | タスクのデータ保持と期限切れ判定ロジックの提供 |
| Requirements | 1.1, 1.4, 2.1, 2.2, 2.3, 3.1, 3.2, 3.3 |

**Responsibilities & Constraints**
- `due_date: date | None = None` フィールドを保持する
- `is_overdue()` メソッドで期限切れ判定を提供する
- 他レイヤーに依存しない（純粋なデータ・ロジック層）

**Dependencies**
- External: `datetime.date` — 期限日型・当日取得 (P0)

**Contracts**: Service [x]

##### Service Interface

```python
from dataclasses import dataclass
from datetime import date

@dataclass
class Task:
    id: int
    title: str
    done: bool = False
    due_date: date | None = None

    def is_overdue(self, today: date | None = None) -> bool:
        if self.due_date is None or self.done:
            return False
        return self.due_date < (today or date.today())
```

- Preconditions: なし
- Postconditions: `due_date` が None または `done=True` の場合、常に False を返す
- Invariants: `due_date < today` かつ `done=False` の場合のみ True

**Implementation Notes**
- `today` パラメータはテスト時の基準日注入用。Task 生成時には `date.today()` を呼ばない。
- バリデーション（過去日付拒否）は CLI 境界で行う。Task コンストラクタにバリデーションを持ち込まない。

### Storage Layer

#### Storage

| Field | Detail |
|-------|--------|
| Intent | Task の JSON 永続化と日付型のシリアライズ・デシリアライズ |
| Requirements | 5.1, 5.2 |

**Responsibilities & Constraints**
- `_task_to_dict()`: Task → dict への変換（`due_date` を ISO 文字列または null に変換）
- `_dict_to_task()`: dict → Task への変換（`due_date` キーが存在しない場合は None）
- `vars(t)` の直接使用を廃止し、専用シリアライザ関数に置き換える

**Dependencies**
- Inbound: Task — シリアライズ対象 (P0)
- External: `json` — JSON エンコード/デコード (P0)

**Contracts**: State [x]

##### State Management

```python
def _task_to_dict(task: Task) -> dict:
    return {
        "id": task.id,
        "title": task.title,
        "done": task.done,
        "due_date": task.due_date.isoformat() if task.due_date else None,
    }

def _dict_to_task(data: dict) -> Task:
    raw = data.get("due_date")
    due_date = date.fromisoformat(raw) if raw else None
    return Task(id=data["id"], title=data["title"], done=data["done"], due_date=due_date)
```

- State model: JSON ファイルに `due_date: "YYYY-MM-DD" | null` として永続化
- Persistence & consistency: `due_date` キーなし旧データは `None` として読み込む（後方互換）

**Implementation Notes**
- `load()`: `[Task(**item) for item in ...]` → `[_dict_to_task(item) for item in ...]` に変更
- `save()`: `[vars(t) for t in tasks]` → `[_task_to_dict(t) for t in tasks]` に変更

### CLI Layer

#### add コマンド（拡張）

| Field | Detail |
|-------|--------|
| Intent | --due-date オプションの受理・バリデーション・Task 生成への受け渡し |
| Requirements | 1.1, 1.2, 1.3, 1.4 |

**Contracts**: API [x]

##### API Contract

| オプション | 形式 | 必須 | バリデーション | エラー |
|-----------|------|------|--------------|-------|
| `--due-date` | `YYYY-MM-DD` | 任意 | 形式チェック → 過去日チェック | ClickException |

```python
@cli.command()
@click.argument("title")
@click.option("--due-date", "due_date", default=None, help="期限日 YYYY-MM-DD")
def add(title: str, due_date: str | None) -> None:
    parsed_due: date | None = None
    if due_date is not None:
        try:
            parsed_due = date.fromisoformat(due_date)
        except ValueError:
            raise click.ClickException("期限日は YYYY-MM-DD 形式で指定してください")
        if parsed_due < date.today():
            raise click.ClickException("期限日には本日以降の日付を入力してください")
    ...
```

**Implementation Notes**
- バリデーションは CLI 境界で完結。`Task` コンストラクタにバリデーションロジックを持ち込まない。

#### list_tasks コマンド（拡張）

| Field | Detail |
|-------|--------|
| Intent | 期限日・OVERDUE マーカーを含む表示フォーマット |
| Requirements | 2.1, 2.2, 2.3, 3.1, 3.2, 3.3 |

表示フォーマット仕様:

```
[OVERDUE] [ ] {id}: {title} (due: YYYY-MM-DD)   # 期限切れ・未完了
[ ] {id}: {title} (due: YYYY-MM-DD)              # 期限内・未完了・期限あり
[ ] {id}: {title}                                # 期限なし・未完了
[x] {id}: {title} (due: YYYY-MM-DD)              # 完了・期限あり
```

#### overdue コマンド（新規）

| Field | Detail |
|-------|--------|
| Intent | 期限切れタスク（未完了かつ due_date < today）のみを一覧表示 |
| Requirements | 4.1, 4.2 |

```python
@cli.command()
def overdue() -> None:
    """期限切れ（due_date < today かつ done=False）のタスクを一覧表示する。"""
    tasks = load()
    overdue_tasks = [t for t in tasks if t.is_overdue()]
    if not overdue_tasks:
        click.echo("期限切れのタスクはありません。")
        return
    for t in overdue_tasks:
        click.echo(f"[OVERDUE] [ ] {t.id}: {t.title} (due: {t.due_date})")
```

## Data Models

### Domain Model

```
Task (Aggregate Root)
├── id: int                — 識別子
├── title: str             — タスク名
├── done: bool             — 完了フラグ
└── due_date: date | None  — 期限日（任意）

Business rule: is_overdue = (due_date is not None) AND (done is False) AND (due_date < date.today())
```

### Physical Data Model

JSON ストレージ形式（`~/.todo-cli/tasks.json`）:

```json
[
  {"id": 1, "title": "買い物", "done": false, "due_date": "2026-06-30"},
  {"id": 2, "title": "古いタスク", "done": false},
  {"id": 3, "title": "完了済み", "done": true, "due_date": "2026-06-01"}
]
```

後方互換: `due_date` キーなし → `_dict_to_task` 内の `data.get("due_date")` により `None` として扱う。

## Error Handling

### Error Categories and Responses

| エラー種別 | 条件 | レスポンス |
|-----------|------|----------|
| 無効日付形式 | YYYY-MM-DD 以外の文字列 | `ClickException: "期限日は YYYY-MM-DD 形式で指定してください"` |
| 過去日付 | due_date < date.today() | `ClickException: "期限日には本日以降の日付を入力してください"` |
| 期限切れタスクなし | overdue コマンドで該当なし | `echo("期限切れのタスクはありません。")` (exit_code=0) |

ストレージエラー（ファイル破損等）は既存の処理に委ねる（本仕様のスコープ外）。

## Testing Strategy

### Unit Tests（test_cli.py への追加）

**期限日設定 (REQ 1):**
- `add --due-date` に有効な将来日付を指定した場合、タスクが作成され exit_code=0（1.1）
- `add --due-date` に無効な形式（例: `"2026/06/30"`）を指定した場合、exit_code != 0（1.2）
- `add --due-date` に過去日付を指定した場合、exit_code != 0（1.3）
- `add` で `--due-date` 省略時、タスクが作成される（1.4）

**期限日表示 (REQ 2):**
- `list` 実行時、期限日あり未完了タスクに `due: YYYY-MM-DD` が含まれる（2.1）
- `list` 実行時、期限日なしタスクには `due:` が含まれない（2.2）

**期限切れ識別 (REQ 3):**
- 期限が昨日のタスク → `list` 出力に `[OVERDUE]` が含まれる（3.1）
- 期限が当日のタスク → `list` 出力に `[OVERDUE]` が含まれない（3.2）
- 完了済みタスクの期限が過去 → `list` 出力に `[OVERDUE]` が含まれない（3.3）

**overdue コマンド (REQ 4):**
- 期限切れタスクがある場合、`overdue` でそのタスクが表示される（4.1）
- 期限切れタスクがない場合、`overdue` で「期限切れのタスクはありません。」が表示される（4.2）

**後方互換 (REQ 5):**
- `due_date` キーなし旧データを直接 JSON に書き込み → `list` がエラーなく表示される（5.1）
- `add --due-date` で作成したタスクを `list` で確認 → 同じ期限日が表示される（5.2）

E2E: Click の `CliRunner` による統合テストで各コマンドフローを検証。`monkeypatch.setenv("TODO_STORAGE", ...)` でテスト用ストレージを分離する。
