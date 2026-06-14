# 変更設計書

**文書番号：** CHD-CR-001
**対象CR：** CR-001
**タイトル：** タスクへの期限管理機能追加
**作成日：** 2026-06-13
**作成者：** AI（xddp-designer-agent）
**版数：** 1.0

---

## 1. 変更概要

| 項目 | 内容 |
|------|------|
| 採用方式 | 案B：today 取得関数分離 + save() フィルタ方式（DSN-CR-001-comparison.md Section 4） |
| 変更ファイル数 | 3件（todo/models.py・todo/storage.py・todo/cli.py）＋テスト追加（tests/test_cli.py） |
| 参照資料 | CRS-CR-001 v1.5、SPO-CR-001 v1.2、DSN-CR-001 v1.0（インデックス）、DSN-CR-001-approach-B.md、DSN-CR-001-comparison.md v1.1 |

**採用理由サマリー：**
SPO §5.6「必須制約」（`datetime.date.today()` のテスト可能性確保）への直接対応として、today 取得を `_get_today()` ヘルパーに分離する案Bを採用する。`mock.patch("todo.cli._get_today")` 一箇所での境界値テスト（SP-003-001.003 当日判定）が明確に実現でき、テスト工程での手戻りリスクを設計段階で排除する。バリデーション分離ヘルパー `_validate_due_date()` は将来の `update` コマンド追加（CRS §6 気づき#1）における再利用基盤にもなる。

**実装順序制約（必須）：**
`models.py` → `storage.py` → `cli.py` の順で実装すること。`Task(**item)` による辞書アンパックは `Task` dataclass に `due_date=None` デフォルトが設定された後でのみ安全に動作する（SPO §5.6・DSN comparison §5.1 参照）。

---

## 2. 変更対象ファイル一覧

| # | ファイルパス | 変更種別 | 対応SP番号 |
|---|------------|----------|-----------|
| 1 | `todo/models.py` | 変更 | SP-001-002.001、SP-005-001.001、SP-006-001.001 |
| 2 | `todo/storage.py` | 変更 | SP-001-002.001 |
| 3 | `todo/cli.py` | 変更・追加 | SP-001-001.001、SP-001-001.002、SP-002-001.001、SP-002-001.002、SP-003-001.001、SP-003-001.002、SP-003-001.003、SP-004-001.001、SP-004-001.002、SP-004-001.003、SP-004-002.001、SP-006-001.002 |

---

## 3. 詳細設計

> 仕様（SP）単位で変更内容を記述する。1つのSPが複数ファイルにまたがる場合は、そのSP節内でファイルごとに記述する。

---

### 3.1 SP-001-002.001 / SP-005-001.001 / SP-006-001.001：Task dataclass への due_date フィールド追加

`Task` dataclass に `due_date: Optional[str] = None` フィールドを追加し、既存 JSON（due_date フィールドなし）の読み込み後方互換性を確保する。デフォルト値 `None` は SP-005-001.001 のフォールバック要件と、SP-006-001.001 の「期限日なし」状態の表現を兼ねる。

**変更ファイル：** `todo/models.py`（変更）

#### Before 設計

> 出典: SPO-CR-001 §2.A.2・実ソースコード（`todo/models.py`）

| 種別 | 名称 | 定義 |
|------|------|------|
| データクラス | `Task` | `id: int, title: str, done: bool = False` |

```mermaid
classDiagram
    class Task {
        +id: int
        +title: str
        +done: bool = False
    }
```
> 変更前 / 出典: SPO-CR-001 §2.A.1

#### After 設計

| 種別 | 名称 | 定義 |
|------|------|------|
| データクラス | `Task` | `id: int, title: str, done: bool = False, due_date: Optional[str] = None` |
| インポート追加 | `Optional` | `from typing import Optional` を models.py に追加 |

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
        +_storage_path() Path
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
> 変更後 / 出典: DSN-CR-001-approach-B.md 構造体関連図

#### 変更仕様

- `due_date: Optional[str] = None` フィールドを `done: bool = False` の後に追加する（SP-006-001.001：YYYY-MM-DD 文字列または None）
- `from typing import Optional` のインポートを models.py 冒頭に追加する
- デフォルト値 `None` により、`Task(**item)` でのデシリアライズ時に `due_date` キーが JSON に存在しない場合も TypeError を発生させない（SP-005-001.001 フォールバック）
- 既存 JSON ファイルへの `due_date: null` の追記・変換は行わない（ADR-001・SP-005-001.001）

**制約・前提条件：**
- この変更を `storage.py` および `cli.py` の変更より先行して実施すること（実装順序制約）
- `done: bool = False` はデフォルト値付きフィールドであるため、後続のフィールド `due_date: Optional[str] = None` も必ずデフォルト値を持つこと（Python dataclass のフィールド順序規則）

**実装ガイド：**
- `due_date` 値域：YYYY-MM-DD 形式の文字列（ISO 8601 日付形式）または `None`。時刻情報を含まない。文字列型として保持し、`datetime.date` への変換は cli.py 側で行う

---

### 3.2 SP-001-002.001：save() の None フィールド除外

`save()` 内で `due_date=None` のタスクを JSON に保存する際に `"due_date": null` が出力されないよう、None 値を除外するフィルタロジックを追加する。

**変更ファイル：** `todo/storage.py`（変更）

#### Before 設計

> 出典: 実ソースコード（`todo/storage.py:22-26`）

| 種別 | 名称 | 定義 |
|------|------|------|
| 関数 | `save` | `(tasks: list[Task]) -> None` |
| 内部動作 | シリアライズ | `[vars(t) for t in tasks]` を `json.dump` に渡す。`vars(t)` はフィールド全件を辞書化するため、`due_date=None` 追加後は `"due_date": null` が出力される |

#### After 設計

| 種別 | 名称 | 定義 |
|------|------|------|
| 関数 | `save` | `(tasks: list[Task]) -> None`（シグネチャ変更なし） |
| 内部動作 | シリアライズ | `[{k: v for k, v in vars(t).items() if v is not None} for t in tasks]` を `json.dump` に渡す。`due_date=None` のタスクは `due_date` キーを除外して出力する |

```mermaid
sequenceDiagram
    participant CLI as cli.py
    participant SAVE as storage.py<br/>save(tasks)
    participant FS as tasks.json

    CLI->>SAVE: save(tasks)
    SAVE->>SAVE: [{k: v for k, v in vars(t).items() if v is not None}<br/>for t in tasks]<br/>（None フィールドを除外した辞書リストを生成）
    SAVE->>FS: json.dump(filtered_list, f, indent=2, ensure_ascii=False)
    FS-->>SAVE: 書き込み完了
    SAVE-->>CLI: None
```

#### 変更仕様

- `json.dump` の第1引数を `[vars(t) for t in tasks]` から `[{k: v for k, v in vars(t).items() if v is not None} for t in tasks]` に変更する
- フィルタ条件は `if v is not None`（`if v` ではない）：`done=False`、空文字列 `title=""` 等の falsy 値は除外しない（SP-001-002.001 備考・DSN comparison §5.1）
- `load()` 関数本体は変更しない。`Task(**item)` アンパックが `Task.due_date=None` デフォルトにより自動フォールバックする（SP-005-001.001）

**制約・前提条件：**
- `models.py` の変更（Task への `due_date` フィールド追加）が先行して完了していること
- `save()` のシグネチャ `(tasks: list[Task]) -> None` は変更しない（外部インタフェース維持）
- 非アトミック書き込み（上書き保存）の動作は既存と同一。変更しない
- `done=False` は `False is not None` であるため除外されないことを確認すること

**実装ガイド：**
- `vars(t)` 方式を踏襲する理由：現行実装が既に `vars(t)` を使用しており、コードスタイルの一貫性を優先する（DSN comparison §5.1）。ネストされた dataclass がない限り `dataclasses.asdict()` と動作は同等だが、将来フィールド追加時に再評価すること

---

### 3.3 SP-001-001.001：add コマンドへの `--due-date` オプション追加

**変更ファイル：** `todo/cli.py`（変更）

`add` コマンドに省略可能な `--due-date <YYYY-MM-DD>` オプションを追加し、指定時は `Task` 生成時に `due_date` を渡す。

#### Before 設計

> 出典: 実ソースコード（`todo/cli.py:11-19`）

| 種別 | 名称 | 定義 |
|------|------|------|
| CLIコマンド | `add` | `@cli.command()`, `@click.argument("title")`, `def add(title: str) -> None` |
| Task 生成 | `Task(id=new_id, title=title)` | `due_date` 引数なし |

#### After 設計

| 種別 | 名称 | 定義 |
|------|------|------|
| CLIコマンド | `add` | `@cli.command()`, `@click.argument("title")`, `@click.option("--due-date", default=None, help="期限日 (YYYY-MM-DD)")`, `def add(title: str, due_date: Optional[str]) -> None` |
| Task 生成 | `Task(id=new_id, title=title, due_date=due_date)` | `due_date` を渡す |
| 成功時 echo | `click.echo(f"Added: [{new_id}] {title}")` | `--due-date` 指定有無にかかわらず変更しない。`due_date` は echo に含めない（DSN-CR-001-approach-B.md:106 参照） |

**add 関数内の処理順序（実装ガイド）：**

| ステップ | 処理内容 | 備考 |
|--------|----------|------|
| 1 | `if due_date is not None:` ガード | `due_date` が `None`（省略時）はスキップ |
| 2 | `_validate_due_date(due_date)` 呼び出し | ガード内。バリデーション失敗時は `click.ClickException` を raise して以降の処理を実行しない |
| 3 | `tasks = load()` | バリデーション通過後にストレージを読み込む |
| 4 | `new_id = max((t.id for t in tasks), default=0) + 1` | 採番 |
| 5 | `tasks.append(Task(id=new_id, title=title, due_date=due_date))` | Task 生成（`_validate_due_date` 呼び出し後） |
| 6 | `save(tasks)` | 保存 |
| 7 | `click.echo(f"Added: [{new_id}] {title}")` | 成功 echo（`due_date` は含めない） |

#### 変更仕様

- `@click.option("--due-date", default=None, help="期限日 (YYYY-MM-DD)")` デコレータを追加する（SP-001-001.001）
- 関数シグネチャを `def add(title: str, due_date: Optional[str]) -> None` に変更する
- `due_date is not None` の場合のみ `_validate_due_date(due_date)` を呼び出す。呼び出し位置は `load()` および `Task` 生成より前（処理順序ステップ1〜2）。バリデーション失敗時は `click.ClickException` が raise され、タスクは追加されない（SP-001-001.002、3.4 節参照）
- Task 生成を `Task(id=new_id, title=title, due_date=due_date)` に変更する
- 成功時 echo フォーマットは `f"Added: [{new_id}] {title}"` のまま変更しない。`--due-date` 指定の有無にかかわらず `due_date` を echo に含めない（CRS に成功 echo の変更要求なし、DSN approach-B 設計と一致）
- `click` の `--due-date` オプションは `due_date` 変数として渡される（Click の命名変換：ハイフンをアンダースコアに自動変換）

**制約・前提条件：**
- `--due-date` オプションを省略した場合（`due_date=None`）は `_validate_due_date()` を呼び出さない。バリデーションは `due_date is not None` の場合のみ実行する
- `_validate_due_date(due_date)` の呼び出しは `load()` より前に配置すること（バリデーション失敗時にストレージアクセスを発生させない）
- `_get_today()` は `_validate_due_date()` 内部の段階(3) から間接的に呼び出される。`add` 関数内で直接 `_get_today()` を呼び出さない
- CLI インタフェースとして `--due-date` 省略時と `--due-date` 指定時の両方が動作すること（後方互換性）
- `from typing import Optional` を cli.py の冒頭インポートに追加すること

---

### 3.4 SP-001-001.002：`_validate_due_date()` ヘルパーによる3段階バリデーション

**変更ファイル：** `todo/cli.py`（追加）

`--due-date` オプション値の3段階バリデーションを担うモジュールレベルプライベート関数 `_validate_due_date()` を cli.py に追加する。バリデーション失敗時は `click.ClickException` を raise し、タスクを追加しない。

#### Before 設計

（新規追加）

#### After 設計

| 種別 | 名称 | 定義 |
|------|------|------|
| プライベート関数 | `_validate_due_date` | `(due_date: str) -> None`。バリデーション失敗時は `click.ClickException` を raise する。正常時は `None` を返す |

**バリデーション段階定義：**

| 段階 | 検証内容 | 失敗時エラーメッセージ | raise 方法 |
|------|----------|----------------------|-----------|
| (1) パターンマッチ | `re.fullmatch(r"\d{4}-\d{2}-\d{2}", due_date)` で YYYY-MM-DD 形式に一致するか | `期限日は YYYY-MM-DD 形式で入力してください（例: 2026-06-15）` | `raise click.ClickException(...)` |
| (2) カレンダー存在 | `datetime.date.fromisoformat(due_date)` で存在する日付か（ValueError をキャッチ）。パースした `datetime.date` 値を変数 `parsed` に代入し段階(3)で再利用する | `期限日は YYYY-MM-DD 形式で入力してください（例: 2026-06-15）` | `raise click.ClickException(...)` |
| (3) 過去日付拒否 | `parsed < _get_today()` で実行日より前の日付か | `期限日には本日以降の日付を入力してください（例: 2026-06-15）` | `raise click.ClickException(...)` |

```mermaid
flowchart TD
    IN["_validate_due_date(due_date: str) 呼び出し"]
    P1{"段階(1)\nre.fullmatch(\n  r'\\d{4}-\\d{2}-\\d{2}',\n  due_date\n) is None ?"}
    E1["raise click.ClickException\n期限日は YYYY-MM-DD 形式で入力してください\n（例: 2026-06-15）"]
    P2{"段階(2)\ndatetime.date.fromisoformat(due_date)\n→ ValueError ?"}
    E2["raise click.ClickException\n期限日は YYYY-MM-DD 形式で入力してください\n（例: 2026-06-15）"]
    P3{"段階(3)\nparsed < _get_today() ?"}
    E3["raise click.ClickException\n期限日には本日以降の日付を入力してください\n（例: 2026-06-15）"]
    OK["return None\n（正常終了）"]

    IN --> P1
    P1 -->|"True（不一致）"| E1
    P1 -->|"False（一致）"| P2
    P2 -->|"True（ValueError）"| E2
    P2 -->|"False（正常）"| P3
    P3 -->|"True（過去日付）"| E3
    P3 -->|"False（本日以降）"| OK
```
> 変更後 / 出典: DSN-CR-001-comparison.md §5.3

#### 変更仕様

- `_validate_due_date(due_date: str) -> None` を cli.py のモジュールレベルに追加する（`add` 関数定義より前に配置する）
- 段階(1)(2) は同一エラーメッセージを使用する（SP-001-001.002 備考：フォーマット不一致とカレンダー検証の区別を行わない設計方針）
- 段階(2) の `datetime.date.fromisoformat()` の戻り値を変数 `parsed` に代入し、段階(3) で `_get_today()` との比較に再利用する（`fromisoformat()` の二重呼び出し禁止）
- 例示日付 `2026-06-15` は固定文字列とする（実行時に動的生成しない）
- `import re` および `import datetime` を cli.py の冒頭インポートに追加する
- エラーメッセージは Click が標準エラー出力に `Error: {message}` の形式で出力する（`click.ClickException` 標準挙動）

**制約・前提条件：**
- `click.ClickException` を raise すること（ルールブック：「CLIエラーを sys.exit() で直接終了禁止 → click.ClickException を raise すること」）
- 段階(3) の過去日付判定は `_get_today()` 経由で today を取得すること（直接 `datetime.date.today()` を呼び出さない。SP-006-001.002・SPO §5.6 必須制約）
- 段階(3) の判定は `parsed < _get_today()`（厳密な小なり比較）とし、当日（`parsed == _get_today()`）はエラーにしない（SP-003-001.003）

---

### 3.5 SP-006-001.002：`_get_today()` ヘルパーによる today 取得分離

**変更ファイル：** `todo/cli.py`（追加）

`datetime.date.today()` の呼び出しを `_get_today()` ヘルパーに集約し、テスト時に `mock.patch("todo.cli._get_today")` で差し替え可能にする。

#### Before 設計

（新規追加。現行 cli.py に `datetime` の参照は存在しない。SPO-CR-001 §5.6 参照）

#### After 設計

| 種別 | 名称 | 定義 |
|------|------|------|
| プライベート関数 | `_get_today` | `() -> datetime.date`。`datetime.date.today()` を返す。テスト時は `mock.patch("todo.cli._get_today")` で差し替え可能 |

#### 変更仕様

- `_get_today() -> datetime.date` を cli.py のモジュールレベルに追加する（`_validate_due_date` の前に配置する）
- `list_tasks()`・`overdue()`・`_validate_due_date()` の段階(3) は今後 `today` を `_get_today()` 経由で取得すること。`datetime.date.today()` をこれらの関数内で直接呼び出さない
- この設計意図：SP-006-001.002 備考「today の取得処理を差し替え可能な形で実装することを推奨」および SPO §5.6「必須制約」への対応。テスト時は `mock.patch("todo.cli._get_today", return_value=datetime.date(YYYY, MM, DD))` で当日日付を固定できる

**制約・前提条件：**
- `_get_today()` は `datetime.date` 型（`datetime.datetime` ではない）を返すこと（SP-006-001.001）
- `_get_today()` の呼び出し元と呼び出し位置は下表のとおり。`add` 関数内では直接呼び出さない（`_validate_due_date()` 経由の間接呼び出しのみ）

| 呼び出し元関数 | 呼び出し位置 | 用途 |
|--------------|------------|------|
| `_validate_due_date()` | 段階(3) 過去日付判定の比較直前 | `parsed < _get_today()` の右辺 |
| `list_tasks()` | `for t in tasks:` ループの直前（1回のみ） | `today = _get_today()` として変数に保存 |
| `overdue()` | リスト内包表現（絞り込み）の直前（1回のみ） | `today = _get_today()` として変数に保存 |

---

### 3.6 SP-002-001.001 / SP-002-001.002 / SP-003-001.001 / SP-003-001.002 / SP-003-001.003：list コマンドの表示ロジック変更

**変更ファイル：** `todo/cli.py`（変更）

`list_tasks()` に期限切れ判定と表示フォーマット分岐を追加する。

#### Before 設計

> 出典: 実ソースコード（`todo/cli.py:22-31`）

| 種別 | 名称 | 定義 |
|------|------|------|
| CLIコマンド | `list_tasks` | `def list_tasks() -> None`。全タスクを `[{status}] {t.id}: {t.title}` 形式で表示 |
| 表示フォーマット | 単一 | `[{status}] {t.id}: {t.title}`（期限日表示なし、OVERDUE 判定なし） |

```mermaid
sequenceDiagram
    participant User as CLIユーザー
    participant CLI as cli.py list_tasks()
    participant Storage as storage.py load()

    User->>CLI: todo list
    CLI->>Storage: load()
    Storage-->>CLI: list[Task]
    alt tasks が空
        CLI-->>User: "No tasks."
    else
        loop 各タスク t
            CLI->>CLI: status = "x" if t.done else " "
            CLI-->>User: "[{status}] {t.id}: {t.title}"
        end
    end
```
> 変更前 / 出典: SPO-CR-001 §2.A.3

#### After 設計

| 種別 | 名称 | 定義 |
|------|------|------|
| CLIコマンド | `list_tasks` | `def list_tasks() -> None`（シグネチャ変更なし） |
| 表示フォーマット（期限切れ） | OVERDUE 表示 | `[OVERDUE] [{status}] {t.id}: {t.title} (due: {t.due_date})`（条件：`t.due_date is not None` AND `not t.done` AND `datetime.date.fromisoformat(t.due_date) < today`） |
| 表示フォーマット（期限日あり・非期限切れ） | 通常 due 表示 | `[{status}] {t.id}: {t.title} (due: {t.due_date})`（条件：`t.due_date is not None` AND 上記OVERDUE条件に非該当） |
| 表示フォーマット（期限日なし） | 従来表示 | `[{status}] {t.id}: {t.title}`（条件：`t.due_date is None`）（SP-002-001.002：変更なし） |

**表示分岐判定フロー：**

```mermaid
flowchart TD
    START["各タスク t の処理"]
    C1{"t.due_date is not None\nかつ not t.done\nかつ fromisoformat(t.due_date) < today ?"}
    OUT_OD["click.echo\n'[OVERDUE] [{status}] {t.id}: {t.title} (due: {t.due_date})'"]
    C2{"t.due_date is not None ?"}
    OUT_DUE["click.echo\n'[{status}] {t.id}: {t.title} (due: {t.due_date})'"]
    OUT_PLAIN["click.echo\n'[{status}] {t.id}: {t.title}'"]

    START --> C1
    C1 -->|"True（期限切れ）"| OUT_OD
    C1 -->|"False"| C2
    C2 -->|"True（期限日あり・非期限切れ）"| OUT_DUE
    C2 -->|"False（期限日なし）"| OUT_PLAIN
```
> 変更後 / 出典: DSN-CR-001-comparison.md §5.2

#### 変更仕様

- `today = _get_today()` をループ前に一度呼び出し、ループ内では `today` 変数を参照する（毎ループで `_get_today()` を呼び出さない）
- OVERDUE 判定条件：`t.due_date is not None` AND `not t.done` AND `datetime.date.fromisoformat(t.due_date) < today`（3条件すべて必須）
- 完了済みタスク（`t.done=True`）は OVERDUE 判定の第2条件 `not t.done` が False になるため、OVERDUE 表示にならない（SP-003-001.002）
- 当日タスク（`t.due_date == today.isoformat()`）は OVERDUE 判定の第3条件 `< today`（厳密な小なり比較）が False になるため、OVERDUE 表示にならない（SP-003-001.003）
- 期限日なしタスク（`t.due_date is None`）の表示フォーマットを変更しない（SP-002-001.002）
- `datetime.date.fromisoformat(t.due_date)` で `datetime.date` 型に変換してから `today` と比較すること（型安全。文字列比較ではなく日付型比較）

**制約・前提条件：**
- `today` の取得は `_get_today()` 経由とする（SP-006-001.002・SPO §5.6 必須制約）
- タスクリストが空の場合の `"No tasks."` メッセージ出力は既存ロジックを維持する

---

### 3.7 SP-004-001.001 / SP-004-001.002 / SP-004-001.003 / SP-004-002.001：overdue サブコマンドの新規追加

**変更ファイル：** `todo/cli.py`（追加）

`todo overdue` サブコマンドを新規追加する。期限切れ（`due_date < today` かつ `done=False`）タスクを絞り込んで表示し、0件時は専用メッセージを出力する。

#### Before 設計

（新規追加。`todo overdue` コマンドは現行 cli.py に存在しない）

#### After 設計

| 種別 | 名称 | 定義 |
|------|------|------|
| CLIコマンド | `overdue` | `@cli.command()`, `def overdue() -> None`。`due_date < today` かつ `done=False` のタスクを `[OVERDUE]` プレフィックス付きで表示する |
| 絞り込み条件 | OVERDUE フィルタ | `t.due_date is not None` AND `not t.done` AND `datetime.date.fromisoformat(t.due_date) < today` |
| 表示フォーマット（通常） | OVERDUE 表示 | `[OVERDUE] [{status}] {t.id}: {t.title} (due: {t.due_date})`（SP-004-001.003：SP-003-001.001 と同一形式） |
| 表示フォーマット（0件） | 0件メッセージ | `期限切れのタスクはありません。` を標準出力に出力（SP-004-002.001） |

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
    CLI->>CLI: overdue_tasks = [t for t in tasks<br/>if t.due_date is not None and not t.done<br/>and fromisoformat(t.due_date) < today]
    alt overdue_tasks が空（0件）
        CLI-->>User: "期限切れのタスクはありません。"
    else overdue_tasks が1件以上
        loop 各 t in overdue_tasks
            CLI->>CLI: status = "x" if t.done else " "
            CLI-->>User: "[OVERDUE] [{status}] {t.id}: {t.title} (due: {t.due_date})"
        end
    end
```
> 変更後 / 出典: DSN-CR-001-approach-B.md 主処理シーケンス図

#### 変更仕様

- `@cli.command()` デコレータで `overdue` 関数を定義する（SP-004-001.001）
- `today = _get_today()` をリスト内包表現（絞り込み）の前に一度だけ呼び出し、絞り込みフィルタ内では `today` 変数を参照する（毎回 `_get_today()` を呼び出さない。SP-006-001.002・SPO §5.6 必須制約）
- 絞り込み条件：`t.due_date is not None`（期限日なしは除外）AND `not t.done`（完了済みは除外）AND `datetime.date.fromisoformat(t.due_date) < today`（当日は除外）（SP-004-001.002）
- 0件時：`click.echo("期限切れのタスクはありません。")` を出力して終了する（SP-004-002.001）
- 表示フォーマット：`[OVERDUE] [{status}] {t.id}: {t.title} (due: {t.due_date})`（SP-004-001.003：list_tasks と同一フォーマット）
- `status` 変数（`"x" if t.done else " "`）は list_tasks との実装統一性のために計算するが、overdue コマンドの絞り込み条件に `done=False` が含まれるため、表示される `status` は常に `" "` になる

**制約・前提条件：**
- `today` の取得は `_get_today()` 経由とする（SP-006-001.002・SPO §5.6 必須制約）
- overdue コマンドは `cli.py` 末尾（`delete` コマンドの後）に追加すること

---

## 4. トレーサビリティマトリクス

| 仕様ID | 仕様名 | 変更ファイル | 変更シンボル |
|--------|--------|------------|-------------|
| SP-001-001.001 | `--due-date` オプションの追加 | `todo/cli.py` | `add`（Click デコレータ追加・シグネチャ変更） |
| SP-001-001.002 | 不正フォーマット・存在しない日付入力時のエラー出力 | `todo/cli.py` | `_validate_due_date`（新規追加）、`add`（呼び出し追加） |
| SP-001-002.001 | due_date フィールドの保存 | `todo/models.py`、`todo/storage.py` | `Task`（フィールド追加）、`save`（フィルタロジック追加） |
| SP-002-001.001 | 期限日ありタスクの表示フォーマット | `todo/cli.py` | `list_tasks`（フォーマット分岐追加） |
| SP-002-001.002 | 期限日なしタスクの表示フォーマット維持 | `todo/cli.py` | `list_tasks`（既存フォーマット維持） |
| SP-003-001.001 | `[OVERDUE]` プレフィックスの付与位置 | `todo/cli.py` | `list_tasks`（OVERDUE 判定・表示追加）、`overdue`（新規追加） |
| SP-003-001.002 | 完了済みタスクの期限切れ判定除外 | `todo/cli.py` | `list_tasks`（`not t.done` 条件）、`overdue`（`not t.done` 条件） |
| SP-003-001.003 | 当日期限タスクの期限切れ除外 | `todo/cli.py` | `list_tasks`（`< today` 厳密比較）、`overdue`（`< today` 厳密比較） |
| SP-004-001.001 | overdue サブコマンドの追加 | `todo/cli.py` | `overdue`（新規追加） |
| SP-004-001.002 | overdue コマンドの絞り込み条件 | `todo/cli.py` | `overdue`（フィルタ条件） |
| SP-004-001.003 | overdue コマンドの表示フォーマット | `todo/cli.py` | `overdue`（表示ロジック） |
| SP-004-002.001 | 期限切れタスク0件時のメッセージ | `todo/cli.py` | `overdue`（0件メッセージ出力） |
| SP-005-001.001 | due_date フィールド未存在時のフォールバック | `todo/models.py` | `Task`（`due_date=None` デフォルト値） |
| SP-006-001.001 | 期限日の保存フォーマット | `todo/models.py` | `Task`（`due_date: Optional[str]`） |
| SP-006-001.002 | 期限切れ判定における日付比較 | `todo/cli.py` | `_get_today`（新規追加）、`list_tasks`（呼び出し）、`overdue`（呼び出し）、`_validate_due_date`（呼び出し） |

---

## 5. データ設計

### 5.1 データ構造の変更

**Before：`Task` dataclass（`todo/models.py`）**

| フィールド名 | 型 | 必須 | デフォルト | 意味・値域 |
|------------|-----|------|-----------|----------|
| `id` | `int` | ○ | なし | タスク一意識別子。追加時に `max(id)+1` で採番 |
| `title` | `str` | ○ | なし | タスクのタイトル文字列 |
| `done` | `bool` | × | `False` | 完了フラグ。`done` コマンドで `True` に更新 |

> 出典: SPO-CR-001 §2.A.2

**After：`Task` dataclass（`todo/models.py`）**

| フィールド名 | 型 | 必須 | デフォルト | 意味・値域 |
|------------|-----|------|-----------|----------|
| `id` | `int` | ○ | なし | タスク一意識別子。追加時に `max(id)+1` で採番 |
| `title` | `str` | ○ | なし | タスクのタイトル文字列 |
| `done` | `bool` | × | `False` | 完了フラグ。`done` コマンドで `True` に更新 |
| `due_date` | `Optional[str]` | × | `None` | 期限日。YYYY-MM-DD 形式の文字列（ISO 8601）または `None`。時刻情報を含まない。`--due-date` 指定時のみ設定される |

**JSON スキーマ変化（tasks.json 1エントリ）：**

Before（due_date なし）:
```json
{"id": 1, "title": "タスク名", "done": false}
```

After（due_date あり時）:
```json
{"id": 1, "title": "タスク名", "done": false, "due_date": "2026-06-15"}
```

After（due_date なし時）:
```json
{"id": 1, "title": "タスク名", "done": false}
```
（`due_date=None` は JSON に出力しない。save() の None フィルタにより省略）

### 5.2 移行手順・初期状態定義

ADR-001 の決定に従い、コードフォールバック方式のみを実装する。

- 既存 JSON ファイルへの `due_date` フィールドの追記・変換は行わない（SP-005-001.001・ADR-001）
- `load()` 実行時に `Task(**item)` アンパックが行われ、JSON に `due_date` キーが存在しない場合は `Task` dataclass の `due_date=None` デフォルト値が自動適用される
- マイグレーションスクリプト不要。追加実装なし
- 補足（互換シナリオ）：将来的に何らかの経緯で既存 JSON に `"due_date": null` が書き込まれていた場合、`load()` では `Task(**item)` により `due_date=None` として正常に読み込まれる（動作上の問題なし）。ただし当該タスクを `save()` 経由で再書き込みすると、`if v is not None` フィルタにより `due_date` キー自体が除外される（`"due_date": null` から `due_date` キーなしに変化）。フォールバック動作（`due_date` なし = `None` 扱い）には影響しない

---

## 6. インタフェース設計

| 種別 | 名称 | 変更内容 | breaking |
|------|------|----------|---------|
| 関数 | `Task.__init__`（dataclass） | フィールド追加：`due_date: Optional[str] = None`。デフォルト値付きのため既存 `Task(id=..., title=..., done=...)` の呼び出しはそのまま動作する | false |
| 関数 | `save` | シグネチャ変更なし。内部の `json.dump` 第1引数に None フィルタを追加。外部から観測可能な変化：`due_date=None` のタスクを保存した場合に JSON に `"due_date": null` が出力されなくなる | false |
| 関数 | `load` | 変更なし。シグネチャ維持 | false |
| CLIコマンド | `add` | `--due-date <YYYY-MM-DD>` オプションを追加。省略可能（`default=None`）のため既存 `todo add <title>` 呼び出しはそのまま動作する | false |
| CLIコマンド | `list` | 表示フォーマットに期限日・OVERDUE プレフィックスを追加。既存の期限日なしタスクの表示フォーマットは変更しない | false |
| CLIコマンド | `overdue` | 新規追加 | false |
| プライベート関数 | `_get_today` | 新規追加（`todo/cli.py` 内。外部公開インタフェースではない） | false |
| プライベート関数 | `_validate_due_date` | 新規追加（`todo/cli.py` 内。外部公開インタフェースではない） | false |

---

## 7. 確認項目（テスト観点）

| # | 確認内容 | 確認種別 | 対応SP番号 |
|---|----------|----------|-----------|
| 1 | `todo add "タスク"` を `--due-date` なしで実行したとき、タスクが正常に追加され JSON に `due_date` フィールドが含まれないこと | 正常系 | SP-001-001.001、SP-001-002.001 |
| 2 | `todo add "タスク" --due-date 2026-06-15` を実行したとき、タスクが正常に追加され JSON エントリに `"due_date": "2026-06-15"` が含まれること。標準出力には `Added: [N] タスク` が出力され、`due_date` は含まれないこと（期待出力例：`Added: [1] タスク`） | 正常系 | SP-001-001.001、SP-001-002.001 |
| 3 | `--due-date 2026/06/15`（スラッシュ区切り）を入力したとき、段階(1) パターンマッチに失敗し `Error: 期限日は YYYY-MM-DD 形式で入力してください（例: 2026-06-15）` が標準エラー出力に表示され、タスクが追加されないこと | 異常系 | SP-001-001.002 |
| 4 | `--due-date 2026-02-30`（カレンダー上に存在しない日付）を入力したとき、段階(2) カレンダー検証に失敗し `Error: 期限日は YYYY-MM-DD 形式で入力してください（例: 2026-06-15）` が標準エラー出力に表示され、タスクが追加されないこと | 異常系 | SP-001-001.002 |
| 5 | `--due-date 2024-01-01`（過去日付）を入力したとき、段階(3) 過去日付検証に失敗し `Error: 期限日には本日以降の日付を入力してください（例: 2026-06-15）` が標準エラー出力に表示され、タスクが追加されないこと。前提条件：`mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13))` で today を `2026-06-13` に固定し、入力 due_date は `"2024-01-01"`（固定 today より過去）を使用すること | 異常系 | SP-001-001.002、SP-006-001.002 |
| 6 | `--due-date 2026-13-01`（存在しない月）を入力したとき、段階(1) に一致するが段階(2) に失敗し、エラーメッセージ `Error: 期限日は YYYY-MM-DD 形式で入力してください（例: 2026-06-15）` が表示されること | 境界値 | SP-001-001.002 |
| 7 | `todo list` で期限日が設定されているタスクが `[{status}] {id}: {title} (due: YYYY-MM-DD)` 形式で表示されること | 正常系 | SP-002-001.001 |
| 8 | `todo list` で期限日が設定されていないタスクが `[{status}] {id}: {title}` 形式（既存フォーマット）で表示され、`(due: -)` 等のプレースホルダーが付与されないこと | 正常系 | SP-002-001.002 |
| 9 | `todo list` で前日以前の期限日（`due_date < today`）かつ `done=False` のタスクに `[OVERDUE]` プレフィックスが付与されること。前提条件：`mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13))` で today を `2026-06-13` に固定し、タスクの `due_date` を `"2026-06-12"`（前日）に設定して検証すること | 正常系 | SP-003-001.001 |
| 10 | `todo list` で当日の期限日（`due_date == today`）のタスクに `[OVERDUE]` が付与されないこと。前提条件：`mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13))` で today を `2026-06-13` に固定し、タスクの `due_date` を `"2026-06-13"`（当日、境界値）に設定して検証すること | 境界値 | SP-003-001.003 |
| 11 | `todo list` で翌日以降の期限日（`due_date > today`）のタスクに `[OVERDUE]` が付与されないこと | 境界値 | SP-003-001.003 |
| 12 | `todo list` で `done=True`（完了済み）かつ期限切れ（`due_date < today`）のタスクに `[OVERDUE]` が付与されず、`(due: YYYY-MM-DD)` 付きの通常表示フォーマット（`[x] {id}: {title} (due: YYYY-MM-DD)`）になること | 正常系 | SP-003-001.002 |
| 13 | `[OVERDUE]` 表示の行フォーマットが `[OVERDUE] [ ] {id}: {title} (due: YYYY-MM-DD)` であること（`[OVERDUE]` が `[{status}]` の前に配置され、スペース1文字で区切られること） | 正常系 | SP-003-001.001 |
| 14 | `todo overdue` を実行したとき、期限切れ（`due_date < today` かつ `done=False`）タスクのみが `[OVERDUE] [ ] {id}: {title} (due: YYYY-MM-DD)` 形式で一覧表示されること。前提条件：`mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13))` で today を `2026-06-13` に固定し、タスクの `due_date` を `"2026-06-12"`（前日）に設定して検証すること | 正常系 | SP-004-001.001、SP-004-001.002、SP-004-001.003 |
| 15 | `todo overdue` で期限切れタスクが0件のとき、`期限切れのタスクはありません。` が標準出力に出力されること | 正常系 | SP-004-002.001 |
| 16 | `todo overdue` で `done=True` の期限切れタスクが出力に含まれないこと。前提条件：`mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13))` で today を `2026-06-13` に固定し、`due_date="2026-06-12"`（前日）かつ `done=True` のタスクを準備して出力に現れないことを確認すること | 正常系 | SP-004-001.002、SP-003-001.002 |
| 17 | `todo overdue` で `due_date` が設定されていないタスク（`due_date=None`）が出力に含まれないこと。前提条件：`mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13))` で today を `2026-06-13` に固定し、`due_date` なしタスクと `due_date="2026-06-12"` タスクを混在させて前者が出力に現れないことを確認すること | 正常系 | SP-004-001.002 |
| 18 | `due_date` フィールドを持たない既存 JSON を読み込んだとき、`load()` が TypeError を発生させず正常に `list[Task]` を返し、`t.due_date` が `None` であること（フォールバックテスト） | 正常系 | SP-005-001.001 |
| 19 | `done=False` のタスクを保存したとき、JSON エントリに `"done": false` が含まれること（`if v is not None` フィルタで `False` が除外されないことの確認） | 境界値 | SP-001-002.001 |
| 20 | `due_date` 付きタスクを `todo done <id>` で完了にした後の JSON エントリに `due_date` フィールドが保持されること（save() の None フィルタが有効な due_date を除外しないことの確認） | 正常系 | SP-001-002.001 |
| 21 | `todo add "タスク"` の実行前後で `todo done <id>` および `todo delete <id>` が正常に動作すること（間接影響確認：due_date 追加後の save() 出力変化がこれらのコマンドに影響しないこと） | 正常系（回帰） | SP-001-002.001（間接） |
| 22 | `--due-date` に当日の日付（実行日と同一の YYYY-MM-DD）を指定したとき、バリデーション段階(3) に失敗せず、タスクが正常に追加されること。前提条件：`mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13))` で today を `2026-06-13` に固定し、入力 due_date を `"2026-06-13"`（当日、境界値）として `_validate_due_date` を通過することを確認すること | 境界値 | SP-001-001.002、SP-003-001.003 |
| 23 | `todo list` で期限日あり・期限日なし・OVERDUE のタスクが混在する場合、各タスクがそれぞれ正しいフォーマットで表示されること | 正常系 | SP-002-001.001、SP-002-001.002、SP-003-001.001 |
| 24 | `--due-date ""`（空文字列）を入力したとき、段階(1) パターンマッチ（`re.fullmatch(r"\d{4}-\d{2}-\d{2}", "")` が `None` を返す）に失敗し、`Error: 期限日は YYYY-MM-DD 形式で入力してください（例: 2026-06-15）` が標準エラー出力に表示され、タスクが追加されないこと | 境界値 | SP-001-001.002 |
| 25 | `title` が空文字列 `""` のタスクを保存したとき、JSON エントリに `"title": ""` が含まれること（`if v is not None` フィルタが空文字列を誤って除外しないことの確認） | 境界値 | SP-001-002.001 |
| 26 | `done=False`（falsy だが None ではない）のタスクを save() で保存したとき、JSON エントリに `"done": false` が含まれ、`done` フィールドが除外されないこと。`if v is not None` フィルタが `False` を保持することを直接確認すること（確認項目#19 の観点を補強） | 境界値 | SP-001-002.001 |

---

## 8. 気づき・提案メモ

| # | 種別 | 内容 | 対応方針 |
|---|------|------|----------|
| 1 | 設計意図の記録 | `_get_today()` は1行の thin wrapper 関数であり過設計に見える可能性があるが、SP-006-001.002 備考および SPO §5.6「必須制約」への対応として設計に明記している。テスト工程で `mock.patch("todo.cli._get_today")` を用いた境界値テストが必須であることをテスト設計書（TSP）に伝達すること | テスト設計工程（TSP）で対応 |
| 2 | 設計意図の記録 | `_validate_due_date()` は現時点で `add` コマンドからのみ呼ばれるため YAGNI 原則への抵触と見られる可能性がある。次回CR候補（CRS §6 気づき#1）として `update` コマンド追加時の再利用を意図した分離設計である旨を実装コメントに記録すること | 実装工程で対応 |
| 3 | 懸念 | `save()` の `if v is not None` フィルタは `done=False`・空文字列 `title=""` 等の falsy 値を正しく保持する。将来 `Task` フィールドに `0` や空文字列を持つ値が追加された場合も同様に保持される。意図通りの動作だが、コードコメントに `if v is not None`（`if v` ではない）の意図を明記すること | 実装工程で対応 |
| 4 | 改善案 | 期限日の更新（`todo update <id> --due-date YYYY-MM-DD`）および期限日クリア機能は本CR外。CRS §6 気づき#1 で次回CR候補として記録済み。`_validate_due_date()` ヘルパーはその際に再利用可能 | 次回CR |
| 5 | 改善案 | 期限切れタスクの期限が近い順でのソート表示は本CR外。CRS §6 気づき#2 参照 | 次回CR |
| 6 | 懸念 | `done` コマンド・`delete` コマンドは `due_date` を直接参照しないが、`save()` 経由の JSON 出力内容が変わる（due_date 付きタスクの場合）。確認項目 #20・#21 で動作確認を行うこと（SPO §5.2・CRS §6 気づき#7 参照） | 実装工程での確認（確認項目 #20・#21 で対応） |
| 7 | 懸念 | `overdue` コマンドの絞り込み条件に `done=False` が含まれるため、`status` 変数の値は常に `" "` になる。これは DSN comparison §6 気づき#2 で確認済みの仕様内動作だが、実装コメントで明示すること | 実装工程で対応 |

---

## 9. 変更履歴

| 版数 | 日付 | 変更者 | 変更内容 |
|------|------|--------|----------|
| 1.0 | 2026-06-13 | AI（xddp-designer-agent） | 初版作成 |
| 1.1 | 2026-06-13 | AI（xddp-designer-agent） | レビュー指摘修正（REV-CR-001-06 Round 1）：指摘#1 Section 3.3 に add コマンド成功時 echo の After 仕様（`f"Added: [{new_id}] {title}"` を変更しない）および処理順序表を追加。確認項目#2 に期待出力を記載。指摘#2 Section 3.7 シーケンス図の絞り込み条件を `t.due_date and ...` から `t.due_date is not None and ...` に統一。指摘#3 確認項目#25（title="" 空文字列保存）を追加。指摘#4 確認項目#5・#9・#10・#22 に `_get_today` モック値と入力 due_date の具体例を追記。指摘#5 Section 3.3 の変更仕様に `_validate_due_date` および `_get_today` の呼び出し位置を明示。Section 3.5 に `_get_today` 呼び出し元一覧表を追加。指摘#6 確認項目#24（`--due-date ""` 空文字列境界値）を追加。指摘#7 Section 3.7 変更仕様に `today = _get_today()` のリスト内包表現前呼び出し旨を追記。指摘#8 Section 5.2 に `"due_date": null` 既存 JSON 再書き込み時の動作を補足。ADDITIONAL_FIXES：確認項目#14・#16・#17 に overdue コマンドのモック値具体例を追記。確認項目#26（done=False の save() フィルタ確認）を追加。Section 3.3 に `_get_today()` の add 関数内間接呼び出しを明示 |
