---
version: "1.0.0"
last-updated-cr: "CR-001"
last-verified-cr: "CR-001"
source: spo
module: "todo"
repo: "todo-cli"
---

# 構造図（クラス図・データ構造） — todo

**リポジトリ:** todo-cli  
**モジュール:** todo  
**最終更新CR:** CR-001  

---

## 1. 文書概要

| 項目 | 内容 |
|---|---|
| 対象モジュール | todo |
| 主要クラス・構造体 | Task（dataclass）・Storage（関数群）・CLI（関数群） |
| バージョン | 1.0.0 |

---

## 2. クラス図

> CR-001 適用後の状態（After）を示す。  
> 出典: SPO-CR-001 §2.A.1（Before）+ CHD-CR-001 §3.1 After 設計

```mermaid
classDiagram
    class Task {
        +id: int
        +title: str
        +done: bool = False
        +due_date: Optional[str] = None
    }
    class Storage {
        +load() list[Task]
        +save(tasks: list[Task]) None
        -_storage_path() Path
    }
    class CLI {
        +add(title: str, due_date: Optional[str]) None
        +list_tasks() None
        +overdue() None
        +done(task_id: int) None
        +delete(task_id: int) None
        +_get_today() datetime.date
        +_validate_due_date(due_date: str) None
    }
    CLI --> Task : "生成・参照"
    CLI --> Storage : "load/save 呼び出し"
    Storage --> Task : "デシリアライズ (Task(**item))\nシリアライズ (vars(t) with None フィルタ)"
```

---

## 3. データ構造定義表

### Task dataclass（`todo/models.py`）

| フィールド名 | 型 | 必須 | デフォルト | 説明 |
|---|---|---|---|---|
| `id` | `int` | ○ | なし | タスク一意識別子。追加時に `max(id)+1` で採番 |
| `title` | `str` | ○ | なし | タスクのタイトル文字列 |
| `done` | `bool` | × | `False` | 完了フラグ。`done` コマンドで `True` に更新 |
| `due_date` | `Optional[str]` | × | `None` | 期限日（YYYY-MM-DD 形式）または `None`（CR-001 追加） |

### Storage 関数群（`todo/storage.py`）

| 関数名 | シグネチャ | 説明 |
|---|---|---|
| `load` | `() -> list[Task]` | JSON から全タスクを読み込む。ファイル不在時は空リストを返す |
| `save` | `(tasks: list[Task]) -> None` | `{k: v for k, v in vars(t).items() if v is not None}` で None 値を除外してから `json.dump` |
| `_storage_path` | `() -> Path` | `TODO_STORAGE` 環境変数または `~/.todo-cli/tasks.json` を返す |

### CLI 関数群（`todo/cli.py`）

| 関数名 | シグネチャ | 説明 |
|---|---|---|
| `add` | `(title: str, due_date: Optional[str] = None) -> None` | CLIコマンド。`--due-date` オプション付き（CR-001 変更） |
| `list_tasks` | `() -> None` | CLIコマンド。期限日・OVERDUE 判定付き（CR-001 変更） |
| `done` | `(task_id: int) -> None` | CLIコマンド。変更なし |
| `delete` | `(task_id: int) -> None` | CLIコマンド。変更なし |
| `overdue` | `() -> None` | CLIコマンド。CR-001 新規追加 |
| `_get_today` | `() -> datetime.date` | プライベートヘルパー。CR-001 新規追加 |
| `_validate_due_date` | `(due_date: str) -> None` | プライベートヘルパー。CR-001 新規追加 |

---

## 4. PAD（問題分析図）

> `_validate_due_date()` の3段階バリデーションフロー（CHD-CR-001 §3.4）

```mermaid
flowchart TD
    IN["_validate_due_date(due_date: str) 呼び出し"]
    P1{"段階(1)\nre.fullmatch(r'\\d{4}-\\d{2}-\\d{2}', due_date) is None ?"}
    E1["raise click.ClickException\n期限日は YYYY-MM-DD 形式で入力してください（例: 2026-06-15）"]
    P2{"段階(2)\ndatetime.date.fromisoformat(due_date)\n→ ValueError ?"}
    E2["raise click.ClickException\n期限日は YYYY-MM-DD 形式で入力してください（例: 2026-06-15）"]
    P3{"段階(3)\nparsed < _get_today() ?"}
    E3["raise click.ClickException\n期限日には本日以降の日付を入力してください（例: 2026-06-15）"]
    OK["return None\n（正常終了）"]

    IN --> P1
    P1 -->|"True（不一致）"| E1
    P1 -->|"False（一致）"| P2
    P2 -->|"True（ValueError）"| E2
    P2 -->|"False（正常）"| P3
    P3 -->|"True（過去日付）"| E3
    P3 -->|"False（本日以降）"| OK
```

---

## 5. 気づき・提案メモ

| # | 種別 | 内容 | 対応方針 |
|---|------|------|----------|
| 1 | 情報 | `save()` の `if v is not None` フィルタは `done=False`・空文字列 `title=""` 等の falsy 値を除外しない。将来フィールドに `0` や空文字列を持つ値が追加された場合も意図通りに動作する | 情報記録のみ |

---

## 6. 変更履歴

| バージョン | CR | 日付 | 変更内容 |
|---|---|---|---|
| 1.0.0 | CR-001 | 2026-06-14 | 初版作成（SPO-CR-001 §2.A.1・§2.A.2 + CHD-CR-001 §3.1・§5.1 After 設計から生成） |
