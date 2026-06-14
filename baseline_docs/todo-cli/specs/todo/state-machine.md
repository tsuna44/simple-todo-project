---
version: "1.0.0"
last-updated-cr: "CR-001"
last-verified-cr: "CR-001"
source: spo
module: "todo"
repo: "todo-cli"
---

# 状態遷移図 — todo

**リポジトリ:** todo-cli  
**モジュール:** todo  
**最終更新CR:** CR-001  

---

## 1. 文書概要

| 項目 | 内容 |
|---|---|
| 対象モジュール | todo |
| 対象エンティティ | Task（タスクエンティティ） |
| バージョン | 1.0.0 |

---

## 2. 状態一覧

| 状態名 | 説明 | 初期状態 | 終了状態 |
|---|---|:---:|:---:|
| 未完了 | `done=False`。期限日あり・なしどちらも存在する。`due_date < today` の場合は `list`・`overdue` コマンドで OVERDUE 表示になるが、状態としては「未完了」のまま | ✅ | |
| 完了済み | `done=True`。`done` コマンドにより移行。`due_date` の有無にかかわらず OVERDUE 表示にはならない | | |
| （削除済み） | タスクストレージから除去済み。`delete` コマンドにより移行 | | ✅ |

---

## 3. 状態遷移図

> 出典: SPO-CR-001 §2.A.4（CR-001 適用後の due_date 注記を含む）

```mermaid
stateDiagram-v2
    [*] --> 未完了 : add コマンド
    未完了 --> 完了済み : done コマンド（t.done = True）
    未完了 --> [*] : delete コマンド
    完了済み --> [*] : delete コマンド

    note right of 未完了
        CR-001 追加後:
        未完了かつ due_date < today → OVERDUE 表示
        （list / overdue コマンドで [OVERDUE] プレフィックスを付与）
        ※ OVERDUE は表示上の状態。Task.done は False のまま
    end note
```

---

## 4. 遷移条件詳細

| 遷移元 | 遷移先 | トリガー・条件 | アクション（副作用） |
|---|---|---|---|
| （初期） | 未完了 | `todo add <title> [--due-date YYYY-MM-DD]` | `Task` を生成してストレージに追加。`due_date` は省略可能（None が許容） |
| 未完了 | 完了済み | `todo done <id>`（対象 ID のタスクが存在すること） | `t.done = True` に更新してストレージに保存 |
| 未完了 | （削除済み） | `todo delete <id>`（対象 ID のタスクが存在すること） | タスクをリストから除去してストレージに保存 |
| 完了済み | （削除済み） | `todo delete <id>`（対象 ID のタスクが存在すること） | タスクをリストから除去してストレージに保存 |

---

## 5. OVERDUE 表示条件（CR-001 追加）

OVERDUE は Task の状態変更ではなく、表示時の派生ステータスである。

| 条件 | 判定 | 説明 |
|---|---|---|
| `t.due_date is not None` AND `not t.done` AND `fromisoformat(t.due_date) < _get_today()` | OVERDUE 表示 | `list`・`overdue` コマンドで `[OVERDUE]` プレフィックスを付与 |
| `t.due_date is not None` AND `not t.done` AND `fromisoformat(t.due_date) == _get_today()` | 通常表示（`due` 付き） | 当日は OVERDUE にならない（SP-003-001.003） |
| `t.done == True` かつ期限切れ | 通常表示（完了済み） | 完了済みは OVERDUE にならない（SP-003-001.002） |
| `t.due_date is None` | 通常表示（`due` なし） | 期限日なしタスクは OVERDUE 判定しない |

---

## 6. 気づき・提案メモ

| # | 種別 | 内容 | 対応方針 |
|---|------|------|----------|
| 1 | 情報 | OVERDUE は Task の永続状態ではなく `list`・`overdue` コマンド実行時点での派生表示ステータス。`Task.done=True` による「OVERDUE の解消」は存在しない（完了済みは OVERDUE 除外で処理される） | 情報記録のみ |

---

## 7. 変更履歴

| バージョン | CR | 日付 | 変更内容 |
|---|---|---|---|
| 1.0.0 | CR-001 | 2026-06-14 | 初版作成（SPO-CR-001 §2.A.4 から生成。CR-001 による OVERDUE 表示条件の注記を追加） |
