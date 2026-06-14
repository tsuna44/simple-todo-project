---
version: "1.0.0"
last-updated-cr: "CR-001"
last-verified-cr: "CR-001"
source: spo
repo: "todo-cli"
---

# データフロー図 — todo-cli

**リポジトリ:** todo-cli  
**最終更新CR:** CR-001  

> 気づきメモは `architecture.md` に記録してください（このファイルには気づきメモセクションなし）。

---

## 1. 文書概要

| 項目 | 内容 |
|---|---|
| 対象リポジトリ | todo-cli |
| DFD種別 | コマンド・ストレージ間のデータフロー |

---

## 2. データフロー図（DFD）

> 出典: SPO-CR-001 §4.2  
> CR-001 で追加された `overdue` コマンドを点線・《新規追加》として反映済み。

```mermaid
graph LR
    USER["CLIユーザー\n(コマンドライン)"]
    ADD["add(title)\ntodo/cli.py"]
    LIST["list_tasks()\ntodo/cli.py"]
    DONE_CMD["done(task_id)\ntodo/cli.py"]
    DEL["delete(task_id)\ntodo/cli.py"]
    OVERDUE["overdue()\ntodo/cli.py\n《新規追加》"]
    SAVE["save(tasks)\ntodo/storage.py"]
    LOAD["load()\ntodo/storage.py"]
    FS[("tasks.json\n~/.todo-cli/tasks.json")]

    USER -->|"todo add TITLE"| ADD
    USER -->|"todo list"| LIST
    USER -->|"todo done ID"| DONE_CMD
    USER -->|"todo delete ID"| DEL
    USER -.->|"todo overdue 《新規》"| OVERDUE

    ADD -->|"save(tasks)"| SAVE
    DONE_CMD -->|"save(tasks)"| SAVE
    DEL -->|"save(new_tasks)"| SAVE
    SAVE -->|"json.dump 書き込み"| FS

    ADD -->|"load()"| LOAD
    LIST -->|"load()"| LOAD
    DONE_CMD -->|"load()"| LOAD
    DEL -->|"load()"| LOAD
    OVERDUE -.->|"load()"| LOAD
    FS -->|"json.load 読み込み"| LOAD
```

---

## 3. データフロー説明

| データフロー | 送信元 | 受信先 | データ内容 | 説明 |
|---|---|---|---|---|
| コマンド入力（add） | CLIユーザー | add() | タイトル文字列・期限日（任意） | CR-001 で `--due-date` オプション追加 |
| コマンド入力（list） | CLIユーザー | list_tasks() | なし（コマンドのみ） | 期限日・OVERDUE 判定を含む表示に変更 |
| コマンド入力（done） | CLIユーザー | done() | タスクID | 変更なし |
| コマンド入力（delete） | CLIユーザー | delete() | タスクID | 変更なし |
| コマンド入力（overdue） | CLIユーザー | overdue() | なし（コマンドのみ） | CR-001 新規追加コマンド |
| タスクリスト読み込み | load() | 各コマンド | `list[Task]`（due_date フィールド追加済み） | `load()` 本体変更なし。Task dataclass の変更により due_date が自動フォールバック |
| タスクリスト書き込み | 各コマンド | save() | `list[Task]` | save() 内の None フィルタにより due_date=None 時は JSON に due_date キーを含めない |
| JSON 読み込み | tasks.json | load() | JSON 配列 | due_date なし既存エントリも正常読み込み（フォールバック） |
| JSON 書き込み | save() | tasks.json | JSON 配列（due_date なし時は該当キー省略） | CR-001 で None フィルタ追加 |

---

## 4. 変更履歴

| バージョン | CR | 日付 | 変更内容 |
|---|---|---|---|
| 1.0.0 | CR-001 | 2026-06-14 | 初版作成（SPO-CR-001 §4.2 から生成）。overdue コマンドを点線で追加 |
