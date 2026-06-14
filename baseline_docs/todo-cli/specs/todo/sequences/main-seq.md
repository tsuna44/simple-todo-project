---
version: "1.0.0"
last-updated-cr: "CR-001"
last-verified-cr: "CR-001"
source: spo
module: "todo"
repo: "todo-cli"
---

# モジュール内シーケンス図 — todo / main

**リポジトリ:** todo-cli  
**モジュール:** todo  
**シナリオ:** 主要コマンドフロー（add・list・overdue）  
**最終更新CR:** CR-001  

---

## 1. 文書概要

| 項目 | 内容 |
|---|---|
| 対象モジュール | todo |
| シナリオ名 | main（SPO §2.A.3 単一セクション・サブセクション見出しなし） |
| 参加者スコープ | モジュール内ファイル間（cli.py ↔ storage.py ↔ models.py） |

---

## 2. シナリオ説明

CR-001 適用後の `add`・`list`・`overdue` コマンドの主要フロー（After 状態）を示す。

- **add コマンド:** `--due-date` オプションと `_validate_due_date()` ヘルパーによる3段階バリデーションを含む
- **list コマンド:** `_get_today()` による today 取得と OVERDUE 判定を含む期限日表示を含む
- **overdue コマンド:** CR-001 新規追加。期限切れタスクのみを絞り込んで表示する

出典: SPO-CR-001 §2.A.3（Before 状態）+ CHD-CR-001 §3.3〜§3.7（After 設計）を合成

---

## 3. シーケンス図

```mermaid
sequenceDiagram
    participant User as CLIユーザー
    participant CLI as cli.py
    participant HELPER as _get_today / _validate_due_date
    participant Storage as storage.py
    participant Models as models.py (Task)
    participant FS as tasks.json

    note over CLI: --- add コマンド（After: CR-001）---
    User->>+CLI: todo add <title> --due-date YYYY-MM-DD
    alt due_date が指定された場合
        CLI->>+HELPER: _validate_due_date(due_date)
        note right of HELPER: 段階(1): 正規表現 YYYY-MM-DD チェック
        note right of HELPER: 段階(2): fromisoformat() でカレンダー存在確認
        note right of HELPER: 段階(3): parsed < _get_today() で過去日付拒否
        HELPER-->>-CLI: None（バリデーション通過）
    end
    CLI->>+Storage: load()
    Storage->>FS: open(path) / json.load()
    FS-->>Storage: [{id, title, done[, due_date]}, ...]
    Storage->>Models: Task(**item) × N
    Models-->>Storage: Task インスタンス × N
    Storage-->>-CLI: list[Task]
    CLI->>Models: Task(id=new_id, title=title, due_date=due_date)
    Models-->>CLI: Task インスタンス
    CLI->>+Storage: save(tasks)
    Storage->>FS: json.dump([{k:v for k,v in vars(t).items() if v is not None} for t in tasks])
    Storage-->>-CLI: None
    CLI-->>-User: "Added: [{new_id}] {title}"

    note over CLI: --- list コマンド（After: CR-001）---
    User->>+CLI: todo list
    CLI->>+Storage: load()
    Storage-->>-CLI: list[Task]
    alt tasks が空
        CLI-->>User: "No tasks."
    else
        CLI->>HELPER: _get_today()
        HELPER-->>CLI: today: datetime.date
        loop 各タスク t
            alt t.due_date is not None AND not t.done AND fromisoformat(t.due_date) < today
                CLI-->>User: "[OVERDUE] [{status}] {t.id}: {t.title} (due: {t.due_date})"
            else t.due_date is not None（非期限切れ）
                CLI-->>User: "[{status}] {t.id}: {t.title} (due: {t.due_date})"
            else due_date is None
                CLI-->>User: "[{status}] {t.id}: {t.title}"
            end
        end
    end
    CLI-->>-User: （表示完了）

    note over CLI: --- overdue コマンド（After: CR-001 新規追加）---
    User->>+CLI: todo overdue
    CLI->>+Storage: load()
    Storage-->>-CLI: list[Task]
    CLI->>HELPER: _get_today()
    HELPER-->>CLI: today: datetime.date
    CLI->>CLI: overdue_tasks = [t for t in tasks<br/>if t.due_date is not None and not t.done<br/>and fromisoformat(t.due_date) < today]
    alt overdue_tasks が空（0件）
        CLI-->>User: "期限切れのタスクはありません。"
    else overdue_tasks が1件以上
        loop 各 t in overdue_tasks
            CLI->>CLI: status = "x" if t.done else " " （絞り込み条件により常に " "）
            CLI-->>User: "[OVERDUE] [{status}] {t.id}: {t.title} (due: {t.due_date})"
        end
    end
    CLI-->>-User: （表示完了）
```

---

## 4. 気づき・提案メモ

| # | 種別 | 内容 | 対応方針 |
|---|------|------|----------|
| 1 | 設計注記 | overdue コマンドのループ内 `status` 変数は絞り込み条件に `done=False` が含まれるため常に `" "`（スペース）となる。list コマンドとの実装統一性のために計算しているが、表示結果は必ず `[ ]` になる（CHD §8 気づき#7） | 情報記録のみ |

---

## 5. 変更履歴

| バージョン | CR | 日付 | 変更内容 |
|---|---|---|---|
| 1.0.0 | CR-001 | 2026-06-14 | 初版作成（SPO-CR-001 §2.A.3 Before + CHD-CR-001 §3.3〜§3.7 After を合成。add コマンドに _validate_due_date() 追加・list コマンドに OVERDUE 判定追加・overdue コマンド新規追加） |
