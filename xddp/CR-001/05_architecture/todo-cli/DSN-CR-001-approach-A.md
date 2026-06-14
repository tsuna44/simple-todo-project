# 実装案A：cli.py インライン today 取得 + save() フィルタ方式

**文書番号：** DSN-CR-001-approach-A  
**親文書：** [DSN-CR-001.md](./DSN-CR-001.md)  
**作成日：** 2026-06-13  
**作成者：** AI（xddp-architect-agent）

---

## 概要

`datetime.date.today()` の取得を `cli.py` 内の各コマンド関数（`list_tasks`・`overdue`）にインライン実装する方式。
`save()` の null フィールド除外は `storage.py:save()` 内に辞書フィルタロジックを追加して実現する。

今回の変更はすべて単一モジュール（todo/）内に完結し、変更ファイルは models.py・storage.py・cli.py の3ファイル。
期限切れ判定の `datetime.date.today()` 呼び出しをコマンド関数本体に直接記述するため、コード量は最小になるが、
`today` の値をテスト時に制御するには `unittest.mock.patch` での差し替えが必要になる。

## 設計方針

### 概略

`datetime.date.today()` の取得を `cli.py` 内の各コマンド関数（`list_tasks`・`overdue`）にインライン実装する方式。`add()` コマンドの3段階バリデーション（パターンマッチ・カレンダー存在検証・過去日付拒否）は関数内にインライン記述し、`datetime.date.today()` を直接呼び出す。`save()` の null フィールド除外は `storage.py:save()` 内の辞書内包表記フィルタで実現する。既存のコーディングスタイル（各コマンド関数が自己完結）を維持しつつ、最小のコード変更量で要求を実装する方式。

### 影響境界

この変更は `todo/` パッケージ内部に閉じた変更。新規モジュール・ファイル追加なし。変更対象ファイル: `todo/models.py`・`todo/storage.py`・`todo/cli.py`。

## 詳細図（要求時生成）

<!-- /xddp.05.arch CR-001 --detail を実行すると、全案で統一された観点・粒度で以下の図が生成されます。
     比較のため全案同時に生成します。個別案のみの生成はサポートしません。 -->

### 構造体関連図

案A では `datetime.date.today()` を `cli.py` 内の各コマンド関数（`list_tasks`・`overdue`）が直接呼び出す。
モジュール境界レベルの依存関係は以下の通り。

```mermaid
graph LR
    subgraph "todo/ パッケージ"
        CLI["cli.py\nadd()\nlist_tasks()\noverdue()\ndone()\ndelete()"]
        MODELS["models.py\nTask dataclass"]
        STORAGE["storage.py\nload()\nsave()"]
    end
    DATETIME["datetime\n(標準ライブラリ)"]
    JSONFILE[("tasks.json")]

    CLI -->|"import Task"| MODELS
    CLI -->|"load() / save()"| STORAGE
    CLI -->|"date.today() インライン呼び出し\n（list_tasks・overdue 各関数）"| DATETIME
    STORAGE -->|"import Task"| MODELS
    STORAGE -->|"ファイル I/O"| JSONFILE
```

### 主処理シーケンス図

`overdue` コマンドのハッピーパス（期限切れタスクが存在する場合）。

```mermaid
sequenceDiagram
    actor User
    participant CLI as cli.py<br/>overdue()
    participant STORAGE as storage.py<br/>load()
    participant DATETIME as datetime<br/>（標準ライブラリ）

    User->>CLI: todo overdue
    CLI->>STORAGE: load()
    STORAGE-->>CLI: list[Task]
    CLI->>DATETIME: datetime.date.today()
    DATETIME-->>CLI: today: date
    CLI->>CLI: [t for t in tasks<br/>if t.due_date and not t.done<br/>and fromisoformat(t.due_date) < today]
    CLI-->>User: [OVERDUE] [ ] {id}: {title} (due: {due_date})<br/>（期限切れタスク数分繰り返し）
```

## システム全体への影響

> 出典: SPO-CR-001（todo モジュール §2 全体アーキテクチャ図）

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

**案A の変更点:**

- `models.py`: `Task` dataclass に `due_date: Optional[str] = None` を追加。既存インターフェース（コンストラクタ引数・シリアライズ）にデフォルト値で後方互換を維持。
- `storage.py:save()`: `vars(t)` による全フィールド辞書化に None 値除外フィルタを追加。シグネチャ変更なし（`save(tasks: list[Task]) -> None` を維持）。
- `cli.py:add()`: `--due-date` オプション追加、3段階バリデーション追加。シグネチャ変更あり（`add(title: str, due_date: Optional[str] = None) -> None`）。
- `cli.py:list_tasks()`: 期限日表示・OVERDUE判定追加。`datetime.date.today()` をインライン取得。シグネチャ変更なし。
- `cli.py:overdue()`: 新規コマンド追加。`datetime.date.today()` をインライン取得。
- `cli.py:done()`・`delete()`: 変更不要。save() 経由の出力内容変化は動作上問題なし（SPO §5.2 参照）。

## メリット

- コードが最もシンプルで行数が少ない。`datetime.date.today()` を関数・引数として分離するオーバーヘッドがない
- 既存の cli.py コーディングスタイル（各コマンド関数が自己完結）と一致しており、コードの一貫性が高い
- 新規ファイル・新規クラス・新規モジュールを追加しないため、変更範囲が SPO §5.1 の 3 ファイルに収まる
- `save()` の None 除外フィルタは1行の内包表記で実現可能（ADR-001 の「コード側フォールバックのみ」方針と整合）
- プロジェクトルールブックの「フェイルファスト・外部境界でのみキャッチ」パターンと一致（CLIコマンド関数が外部境界）

## デメリット

- `datetime.date.today()` がインライン埋め込みのため、当日境界値テスト（`due_date == today` のエッジケース）には `unittest.mock.patch("todo.cli.datetime")` が必要。SPO §5.6 の「必須制約」に対し対応が間接的
- `list_tasks` と `overdue` で `today = datetime.date.today()` が重複する。変更理由が同一（DRY 原則への軽微な違反）
- バリデーションロジック（3段階）が `add` 関数内にインライン記述されるため、将来的に `update` コマンド（次回CR候補）が追加される際に同じロジックをコピーする必要が生じる可能性がある

## 影響ファイル数

3件（todo/models.py・todo/storage.py・todo/cli.py）
+ テスト追加（tests/test_cli.py）で実質4件

---

## 変更履歴

| 版数 | 日付 | 変更者 | 変更内容 |
|------|------|--------|----------|
| 1.0 | 2026-06-13 | AI（xddp-architect-agent） | 初版作成 |
| 1.1 | 2026-06-14 | 人 | `## 実装イメージ` を `## 設計方針`（`### 概略`・`### 影響境界`）に置き換え |
