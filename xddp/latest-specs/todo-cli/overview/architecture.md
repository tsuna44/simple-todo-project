---
version: "1.0.0"
last-updated-cr: "CR-001"
last-verified-cr: "CR-001"
source: spo
repo: "todo-cli"
---

# 全体アーキテクチャ図 — todo-cli

**リポジトリ:** todo-cli  
**最終更新CR:** CR-001  

> 気づきメモは本ファイルの §5 に記録する。

---

## 1. 文書概要

| 項目 | 内容 |
|---|---|
| 対象リポジトリ | todo-cli |
| 構成種別 | シングルリポジトリ・シングルモジュール（todo/） |
| バージョン | 1.0.0 |

---

## 2. 全体アーキテクチャ図

> 出典: SPO-CR-001 §2 全体アーキテクチャ図
> CR-001 では新規モジュール・ファイルの追加なし。既存モジュール構成を維持しつつ
> `cli.py` 内部にヘルパー関数（`_get_today()`・`_validate_due_date()`）が追加された。

```mermaid
graph TB
    CLI["cli.py\n(CLIコマンド定義)"]
    MODELS["models.py\n(Taskデータクラス)"]
    STORAGE["storage.py\n(JSON読み書き)"]
    USER["CLIユーザー"]
    JSONFILE[("tasks.json\n(~/.todo-cli/tasks.json)")]

    USER -->|"コマンド実行"| CLI
    CLI -->|"import Task"| MODELS
    CLI -->|"load() / save()"| STORAGE
    STORAGE -->|"import Task"| MODELS
    STORAGE -->|"ファイルI/O"| JSONFILE
```

---

## 3. モジュール一覧

| モジュール名 | ディレクトリ | 役割 | 最終更新CR |
|---|---|---|---|
| todo | todo/ | CLIコマンド・データモデル・JSONストレージを含むメインモジュール | CR-001 |

---

## 4. コンポーネント別概要

| コンポーネント | ファイル | 提供機能 | CR-001 変更点 |
|---|---|---|---|
| CLI | `todo/cli.py` | 5つのCLIコマンド（add・list・done・delete・overdue）+ 2ヘルパー関数 | `add`（`--due-date` オプション追加）・`list_tasks`（期限日表示・OVERDUE 判定）・`overdue`（新規）・`_get_today()`（新規）・`_validate_due_date()`（新規） |
| データモデル | `todo/models.py` | `Task` dataclass 定義 | `due_date: Optional[str] = None` フィールド追加 |
| ストレージ | `todo/storage.py` | `load()` / `save()` による JSON ファイル I/O | `save()` に `None` フィールド除外フィルタを追加 |

---

## 5. 気づき・提案メモ

| # | 種別 | 内容 | 対応方針 |
|---|------|------|----------|
| 1 | 情報 | CR-001 はシングルモジュール・シングルファイル構成を維持。モジュール追加なし。`cli.py` 内の関数数が増加しているが、アーキテクチャレベルの変更はない | 情報記録のみ |

---

## 6. 変更履歴

| バージョン | CR | 日付 | 変更内容 |
|---|---|---|---|
| 1.0.0 | CR-001 | 2026-06-14 | 初版作成（SPO-CR-001 §2 から生成） |
