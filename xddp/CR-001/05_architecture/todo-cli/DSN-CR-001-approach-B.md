# 実装案B：today 取得関数分離 + save() フィルタ方式

**文書番号：** DSN-CR-001-approach-B  
**親文書：** [DSN-CR-001.md](./DSN-CR-001.md)  
**作成日：** 2026-06-13  
**作成者：** AI（xddp-architect-agent）

---

## 概要

`datetime.date.today()` の取得を `cli.py` 内のモジュールレベルヘルパー関数 `_get_today()` として分離する方式。
`list_tasks`・`overdue` はいずれも `_get_today()` を呼び出す形に統一し、テスト時は
`unittest.mock.patch("todo.cli._get_today")` 一箇所でモックできる構造にする。
`save()` の null フィールド除外は案A と同様に `storage.py:save()` 内に辞書フィルタロジックを追加する。

バリデーションロジック（3段階）は `cli.py` 内の `_validate_due_date(due_date: str) -> None` ヘルパーに分離し、
将来の `update` コマンド追加（次回CR候補）でも再利用可能にする。

SP-006-001.002 の備考「today の取得処理を差し替え可能な形で実装することを推奨」および SPO §5.6 の「必須制約」に
最も直接的に対応する設計方式。

## 設計方針

### 概略

`datetime.date.today()` の取得を `cli.py` 内のモジュールレベルヘルパー関数 `_get_today()` として分離する方式。`list_tasks`・`overdue` はいずれも `_get_today()` を呼び出す形に統一し、テスト時は `unittest.mock.patch("todo.cli._get_today")` 一箇所でモックできる構造にする。バリデーションロジック（3段階）は `_validate_due_date()` ヘルパーに分離することで `add()` コマンドの関数本体をシンプルに保ち、将来の `update` コマンド追加でも再利用可能な設計とする。`save()` の null フィールド除外は案A と同様に辞書内包表記フィルタで実現する。

### 影響境界

この変更は `todo/` パッケージ内部に閉じた変更。新規モジュール・ファイル追加なし。変更対象ファイル: `todo/models.py`・`todo/storage.py`・`todo/cli.py`（`_get_today()`・`_validate_due_date()` の2ヘルパー関数を追加）。

## 詳細図（要求時生成）

<!-- /xddp.05.arch CR-001 --detail を実行すると、全案で統一された観点・粒度で以下の図が生成されます。
     比較のため全案同時に生成します。個別案のみの生成はサポートしません。 -->

### 構造体関連図

案B では `datetime.date.today()` の取得を `_get_today()` ヘルパーに集約し、
`list_tasks`・`overdue` はそのヘルパー経由で today を取得する。
また `_validate_due_date()` ヘルパーが `add` コマンドのバリデーションを担う。
モジュール境界レベルの依存関係は案A と同一だが、`cli.py` 内の関数構造が異なる。

```mermaid
graph LR
    subgraph "todo/ パッケージ"
        subgraph "cli.py"
            ADD["add()"]
            LIST["list_tasks()"]
            OVERDUE["overdue()"]
            DONE["done()"]
            DELETE["delete()"]
            GET_TODAY["_get_today()\n（ヘルパー）"]
            VALIDATE["_validate_due_date()\n（ヘルパー）"]
        end
        MODELS["models.py\nTask dataclass"]
        STORAGE["storage.py\nload() / save()"]
    end
    DATETIME["datetime\n（標準ライブラリ）"]
    JSONFILE[("tasks.json")]

    ADD -->|"バリデーション呼び出し"| VALIDATE
    LIST -->|"today 取得"| GET_TODAY
    OVERDUE -->|"today 取得"| GET_TODAY
    VALIDATE -->|"_get_today() 経由で過去日付判定"| GET_TODAY
    GET_TODAY -->|"date.today()"| DATETIME
    ADD & LIST & OVERDUE & DONE & DELETE -->|"load() / save()"| STORAGE
    ADD & LIST & OVERDUE -->|"import Task"| MODELS
    STORAGE -->|"import Task"| MODELS
    STORAGE -->|"ファイル I/O"| JSONFILE
```

### 主処理シーケンス図

`overdue` コマンドのハッピーパス（期限切れタスクが存在する場合）。

```mermaid
sequenceDiagram
    actor User
    participant CLI as cli.py<br/>overdue()
    participant HELPER as cli.py<br/>_get_today()
    participant STORAGE as storage.py<br/>load()
    participant DATETIME as datetime<br/>（標準ライブラリ）

    User->>CLI: todo overdue
    CLI->>STORAGE: load()
    STORAGE-->>CLI: list[Task]
    CLI->>HELPER: _get_today()
    HELPER->>DATETIME: datetime.date.today()
    DATETIME-->>HELPER: today: date
    HELPER-->>CLI: today: date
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

**案B の変更点:**

- `models.py`: 案A と同一（`Task` dataclass に `due_date: Optional[str] = None` を追加）。
- `storage.py:save()`: 案A と同一（None 値除外フィルタを追加。シグネチャ変更なし）。
- `cli.py`: `_get_today()` ヘルパー関数を追加（モジュールレベル非公開関数）。`_validate_due_date()` ヘルパー関数を追加（バリデーション再利用用）。`add()`・`list_tasks()`・`overdue()` の変更は案A と同内容だが、today 取得および バリデーション呼び出しを各ヘルパー経由に統一。
- モジュール構成・ファイル数は案A と同一（新規ファイル追加なし）。

## メリット

- `_get_today()` を `unittest.mock.patch("todo.cli._get_today")` 一箇所でモックできるため、当日境界値テスト（SP-003-001.003）が容易に実現できる。SPO §5.6 の「必須制約」および SP-006-001.002 備考に直接的に対応
- `list_tasks` と `overdue` の `today` 取得ロジックが `_get_today()` 呼び出しに一元化され、DRY 原則に準拠
- `_validate_due_date()` ヘルパーの分離により、将来の `update` コマンド追加（CRS §6 気づき#1）でバリデーションロジックを再利用可能
- プロジェクトルールブックの「関数・メソッド: snake_case」「プライベート: _prefix」命名規約と一致
- モジュール追加なし・ファイル追加なしのため、案A と同等の影響ファイル数

## デメリット

- 案A と比較して `_get_today()` と `_validate_due_date()` の2関数が追加されるため、コード行数がわずかに増加する（目安: +15〜20行）
- `_validate_due_date()` は現時点では `add` コマンドからのみ呼ばれるため、将来の再利用が実現されない場合には YAGNI 原則への抵触と見られる可能性がある
- `_get_today()` は1行の thin wrapper 関数であり、このためだけの関数追加を過設計と感じる可能性がある

## 影響ファイル数

3件（todo/models.py・todo/storage.py・todo/cli.py）
+ テスト追加（tests/test_cli.py）で実質4件

---

## 変更履歴

| 版数 | 日付 | 変更者 | 変更内容 |
|------|------|--------|----------|
| 1.0 | 2026-06-13 | AI（xddp-architect-agent） | 初版作成 |
| 1.1 | 2026-06-14 | 人 | `## 実装イメージ` を `## 設計方針`（`### 概略`・`### 影響境界`）に置き換え |
