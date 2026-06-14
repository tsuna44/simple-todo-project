# スペックアウト資料（サマリー）

**文書番号：** SPO-CR-001  
**対象CR：** CR-001  
**作成日：** 2026-06-13  
**作成者：** AI（xddp-specout-agent）  
**版数：** 1.2

---

## 1. 調査概要

| 項目 | 内容 |
|------|------|
| 調査起点 | `due_date`（新規フィールド）、`Task`（dataclass）、`add`、`list_tasks`、`overdue`（新規）、`load`、`save` |
| 調査範囲 | `todo/` モジュール全体（cli.py・models.py・storage.py） |
| 検出モジュール数 | 1 モジュール（todo） |
| 既存仕様書 | なし |

---

## 2. 全体アーキテクチャ図

> 影響ファイル総数 3 件（≤ 閾値 10）のため 統合パス を適用。modules/ は生成しない。
> 単一モジュール内の主要コンポーネント（ファイル）と依存方向を示す。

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

## 2.A. todo 内部図

### 2.A.1 データ型関連図（HAS_STRUCT_CHANGE=true 必須生成）

> Task クラスの現状クラス構造（due_date 追加前の現行仕様）を示す。

```mermaid
classDiagram
    class Task {
        +id: int
        +title: str
        +done: bool = False
    }
    class Storage {
        +load() list[Task]
        +save(tasks: list[Task]) None
        +_storage_path() Path
    }
    class CLI {
        +add(title: str) None
        +list_tasks() None
        +done(task_id: int) None
        +delete(task_id: int) None
    }
    CLI --> Task : "生成・参照"
    CLI --> Storage : "load/save 呼び出し"
    Storage --> Task : "デシリアライズ (Task(**item))\nシリアライズ (vars(t))"
```

### 2.A.2 データ構造（HAS_VAR_CHANGE=true 必須生成）

> Task dataclass の現状フィールド定義（due_date 追加前の現行仕様）。

| 識別子 | フィールド名 | 型 | 必須 | デフォルト | 説明 |
|--------|------------|-----|------|-----------|------|
| Task | id | int | ○ | なし | タスク一意識別子。追加時に max(id)+1 で採番 |
| Task | title | str | ○ | なし | タスクのタイトル文字列 |
| Task | done | bool | × | False | 完了フラグ。`done` コマンドで True に更新 |

### 2.A.3 モジュール内シーケンス図（HAS_FUNC_CHANGE=true 必須生成）

> 変更対象関数の現行呼び出しフロー（add・list_tasks・load・save の呼び出し連鎖）。

```mermaid
sequenceDiagram
    participant User as CLIユーザー
    participant CLI as cli.py
    participant Storage as storage.py
    participant Models as models.py (Task)
    participant FS as tasks.json

    note over CLI: --- add コマンド（現行）---
    User->>+CLI: todo add <title>
    CLI->>+Storage: load()
    Storage->>FS: open(path) / json.load()
    FS-->>Storage: [{id, title, done}, ...]
    Storage->>Models: Task(**item) × N
    Models-->>Storage: Task インスタンス × N
    Storage-->>-CLI: list[Task]
    CLI->>Models: Task(id=new_id, title=title)
    Models-->>CLI: Task インスタンス
    CLI->>+Storage: save(tasks)
    Storage->>FS: json.dump([vars(t) for t in tasks])
    Storage-->>-CLI: None
    CLI-->>-User: "Added: [id] title"

    note over CLI: --- list コマンド（現行）---
    User->>+CLI: todo list
    CLI->>+Storage: load()
    Storage-->>-CLI: list[Task]
    loop tasks が空でない間
        CLI->>CLI: status = "x" if t.done else " "
        CLI->>User: click.echo("[{status}] {t.id}: {t.title}")
    end
    CLI-->>-User: （表示完了）

    note over CLI: --- overdue コマンド（新規追加・現行は存在しない）---
    User->>+CLI: todo overdue
    CLI->>+Storage: load()
    Storage-->>-CLI: list[Task]
    CLI->>CLI: today = datetime.date.today()
    loop tasks のうち done=False かつ due_date < today のもの
        CLI->>User: click.echo("[OVERDUE] {t.id}: {t.title} (due: {t.due_date})")
    end
    alt 0件の場合
        CLI->>User: click.echo("期限切れのタスクはありません。")
    end
    CLI-->>-User: （表示完了）
```

### 2.A.4 状態遷移図（タスクの状態）

```mermaid
stateDiagram-v2
    [*] --> 未完了 : add コマンド
    未完了 --> 完了済み : done コマンド（t.done = True）
    未完了 --> [*] : delete コマンド
    完了済み --> [*] : delete コマンド

    note right of 未完了
        due_date 追加後:
        未完了かつ due_date < today → OVERDUE 状態
    end note
```

---

## 3. モジュール間シーケンス図

> todo-cli はシングルリポジトリ・シングルモジュール（todo/）構成であり、モジュール間呼び出しは存在しない。
> ただし、変更対象シンボル（add・load・save 等）はモジュール内の cli.py ↔ storage.py ↔ models.py 間で参照される。
> この呼び出しフローは §2.A.3（モジュール内シーケンス図）に記載した。

対象外（単一モジュール構成。モジュール間シーケンスは §2.A.3 を参照）

---

## 4. データ仕様・副作用・フロー

### 4.1 外部副作用一覧（必須）

| 識別子（関数/メソッド） | ファイルパス | 副作用種別 | 対象（DB表/APIパス/キュー名等） | 備考 |
|---|---|---|---|---|
| add | todo/cli.py | ファイルI/O（書き込み） | tasks.json（`~/.todo-cli/tasks.json` または `TODO_STORAGE` 環境変数） | save() 経由でファイル書き込み |
| done | todo/cli.py | ファイルI/O（書き込み） | tasks.json | save() 経由でファイル書き込み |
| delete | todo/cli.py | ファイルI/O（書き込み） | tasks.json | save() 経由でファイル書き込み |
| list_tasks | todo/cli.py | ファイルI/O（読み込み） | tasks.json | load() 経由。外部状態を変更しない |
| save | todo/storage.py | ファイルI/O（書き込み） | tasks.json | 上書き保存（非アトミック）。全タスクを毎回全量書き込む |
| load | todo/storage.py | ファイルI/O（読み込み） | tasks.json | ファイル不在時は空リストを返す（副作用なし） |
| （副作用なし） | todo/models.py | — | — | 純粋データクラス定義のみ |

### 4.2 データフロー図（DFD）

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

    USER -->|"todo add <title>"| ADD
    USER -->|"todo list"| LIST
    USER -->|"todo done <id>"| DONE_CMD
    USER -->|"todo delete <id>"| DEL
    USER -.->|"todo overdue\n《新規》"| OVERDUE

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

### 4.3 データモデル（エンティティ関連図・データ構造定義）

> SPECOUT_DIAGRAM_LEVEL = standard のため、ER図生成は対象外。
> データ構造の詳細は §2.A.2（データ構造）および §5.1 を参照。

対象外（SPECOUT_DIAGRAM_LEVEL = standard）

---

### 4.4 データアクセスマトリクス（CRUDマトリクス・Read/Writeマトリクス）

> SPECOUT_DIAGRAM_LEVEL = standard のため、CRUDマトリクス生成は対象外。

対象外（SPECOUT_DIAGRAM_LEVEL = standard）

---

### 4.5 モジュール横断グローバル変数・定数

> todo-cli は単一モジュール（todo/）構成のため、モジュール横断グローバル変数・定数は存在しない。

#### モジュール横断グローバル変数

なし

#### モジュール横断共有定数・列挙値

なし

---

## 5. 影響範囲の分析

### 5.1 直接影響箇所

| ファイルパス | 識別子 | 影響種別 | モジュール | 説明 |
|------------|--------|----------|----------|------|
| todo/models.py | Task（dataclass） | 変更必要 | todo | due_date フィールド（Optional[str] = None）を追加する必要がある。デフォルト None でないと既存 JSON 読み込み時（Task(**item)）が TypeError になる |
| todo/cli.py | add | 変更必要 | todo | --due-date オプションを追加し、バリデーション（3段階）と Task 生成時の due_date 引数渡しを実装する |
| todo/cli.py | list_tasks | 変更必要 | todo | 各タスクの due_date 有無・期限切れ判定（due_date < today）に応じて表示フォーマットを変更する |
| todo/cli.py | overdue（新規） | 変更必要（新規） | todo | 新規 `overdue` サブコマンドを追加する。due_date < today かつ done=False のタスクのみを絞り込み表示する |
| todo/storage.py | save | 変更必要 | todo | vars(t) で Task を辞書化する既存実装により due_date フィールドが自動的に JSON に含まれる。ただし due_date=None 時に `"due_date": null` が出力される問題がある（SP-001-002.001 の省略方針との不整合）。null フィールドを除外するロジックが必要（要実装確認） |
| todo/storage.py | load | 変更不要（Task 変更前提） | todo | Task(**item) による辞書アンパックのため、Task dataclass に `due_date: Optional[str] = None` デフォルトを追加することで SP-005-001.001 のフォールバックが自動的に機能する。load() 関数本体の変更は不要だが、models.py（Task）の変更が先行することが前提 |

### 5.2 間接影響箇所（波紋）

| ファイルパス | 識別子 | 影響種別 | モジュール | 説明 |
|------------|--------|----------|----------|------|
| todo/cli.py | done | 要確認 | todo | done コマンドは due_date を変更しないが、save(tasks) 呼び出しを含むため due_date が Task に追加された場合に save() の出力内容が変わる。done コマンド自体の変更は不要だが、動作への影響を確認すること |
| todo/cli.py | delete | 要確認 | todo | delete コマンドは due_date を直接参照しないが、同様に save() の出力変化の影響を受ける可能性がある。動作上の問題はないと判断するが確認推奨 |

### 5.3 影響なしと判断した範囲

- `todo/cli.py` の `cli()` グループ定義（`@click.group()`）: コマンドグループの定義のみ。影響なし
- `todo/storage.py` の `_storage_path()`: ストレージパスの解決ロジック。due_date 変更とは無関係。影響なし
- `todo/storage.py` の `DEFAULT_STORAGE`: モジュール定数。変更不要
- `todo/__init__.py`（存在する場合）: 本調査の grep ヒットなし。影響なし判断

---

### 5.4 エラー・例外パスへの影響

| ファイルパス | 識別子 | 変更前のエラー処理 | 変更後の懸念 | 優先度 |
|---|---|---|---|:---:|
| todo/cli.py | add | ClickException を発生させない（エラーなし） | --due-date バリデーション（3段階）に失敗した場合、標準エラー出力にエラーメッセージを出力してタスク追加せずに終了する処理が必要。SP-001-001.002 の仕様通り。エラーメッセージは固定文字列（動的日付生成なし） | 高 |
| todo/storage.py | load | ファイル不在時: 空リストを返す。既存の Task(**item) でキー不一致時: TypeError（現行は due_date なしの JSON なので現状問題なし） | due_date なし既存データの読み込み: Task dataclass に due_date=None デフォルトが必要（SP-005-001.001）。デフォルトなしで追加すると既存データで TypeError が発生する | 高 |
| todo/cli.py | done | click.ClickException: Task {task_id} not found. | 影響なし（done コマンドは due_date を参照しない） | 低 |
| todo/cli.py | delete | click.ClickException: Task {task_id} not found. | 影響なし（delete コマンドは due_date を参照しない） | 低 |

---

### 5.5 既存テスト状況

| ファイルパス | テストファイル | テスト有無 | テスト可能性 | 備考 |
|---|---|:---:|---|---|
| todo/cli.py | tests/test_cli.py | ✅ あり | DI可能 | TODO_STORAGE 環境変数で monkeypatch 済み。add・list・done・delete の正常系・異常系テスト実装済み。overdue コマンド・due_date 対応のテストは未実装（新規追加が必要） |
| todo/models.py | tests/test_cli.py（間接） | ✅ あり（間接） | DI対象外（純粋データクラス） | models.py 単体テストは存在しないが、cli テスト経由で間接的にカバーされる。DI の対象となる外部依存関係は存在しない純粋 dataclass。due_date フィールド追加後の Task 定義テストは追加推奨 |
| todo/storage.py | tests/test_cli.py（間接） | ✅ あり（間接） | DI可能 | storage.py 単体テストは存在しないが、cli テスト経由で間接的にカバーされる。フォールバック処理（due_date なし JSON の読み込み）のテスト追加が必要 |

---

### 5.6 非機能特性・実装制約の観察

| ファイル/識別子 | 特性種別 | 観察内容 | アーキテクトへの示唆 | 影響度 |
|---|---|---|---|:---:|
| todo/storage.py:save（L26） | その他 | `vars(t)` による Task 全フィールドの自動シリアライズ。`due_date` を Task dataclass に追加するだけで `vars(t)` が自動的に `due_date` を辞書に含める | `due_date=None` 時に JSON に `"due_date": null` が出力される可能性がある。SP-001-002.001 の「due_date 省略方針（null を書かない）」を実現するには、save() に `{k: v for k, v in vars(t).items() if v is not None}` または `dataclasses.asdict` + フィルタ等の実装が必要 | 高 |
| todo/storage.py:load（L19） | その他 | `Task(**item)` による辞書アンパック。due_date キーが辞書にない場合、Task dataclass にデフォルト値がなければ TypeError が発生する | SP-005-001.001 のフォールバック（due_date=None）を実現するには Task dataclass に `due_date: Optional[str] = None` が必須。実装順序として models.py の変更を storage.py / cli.py の変更より先に行うこと | 高 |
| todo/cli.py:overdue（新規）・list_tasks（L23） | 設計制約（必須） | `datetime.date.today()` を使った当日日付取得。現行 cli.py には datetime の参照が一切ない。新規実装で直接 `datetime.date.today()` を埋め込むとテスト時に境界値テストが困難になる | **必須制約**：overdue コマンドおよび list_tasks の期限切れ判定では `datetime.date.today()` を呼び出す箇所を引数デフォルト値または専用関数に分離し、テスト時に差し替え可能な形で実装すること（SP-006-001.002）。この制約を DSN・CHD に明記しなければ TSP 工程での境界値テスト（当日判定）で手戻りが生じる | 高 |

---

## 6. 機能ソースコード対応表

→ [SPO-CR-001-funcmap.md](SPO-CR-001-funcmap.md) を参照。

---

## 7. 変更要求仕様書への反映事項

スペックアウト調査で判明した以下の事項を CRS-CR-001.md に反映・確認すること:

- **SP-001-002.001 の実装補足**: `save()` の `vars(t)` 実装により、`due_date=None` 時に `"due_date": null` が JSON 出力される可能性がある。SP-001-002.001 の「due_date 省略方針」を実現するには `save()` 内で `None` 値のキーを除外するロジックが必要。この実装詳細を CRS の備考または付記Bに追記することを推奨。
- **Task dataclass の変更が前提**: SP-005-001.001 のフォールバック処理は Task dataclass に `due_date: Optional[str] = None` が追加されることを前提とする。CRS §4 の `todo/models.py` 行に「due_date フィールド追加（デフォルト None 必須）」を明記することを推奨。
- **`todo list` 現行フォーマット確認済み**: CRS §6 気づき#5 で「実際のソースコードで現行フォーマットを確認すること」とあった。確認結果: `cli.py:31` の `click.echo(f"[{status}] {t.id}: {t.title}")` が現行フォーマット。`[<完了状態>] <タスクID>: <タイトル>` 形式で SP-002-001.001 の Before 記述と一致。反映不要（確認済み）。
- **overdue コマンドのモジュール配置確認済み**: CRS §4 に `todo/cli.py` への追加が明示されており、確認済み。CRS への追加反映不要。

---

## 8. 調査済みモジュール一覧

| モジュール名 | ディレクトリ | 個別資料 |
|------------|------------|--------|
| todo | todo/ | SPO-CR-001.md § 2.A, § 5（影響ファイル総数 3 件が閾値 10 以下のため modules/ 未生成） |

---

## 9. 気づき・提案メモ

| # | 種別 | 内容 | 対応方針 |
|---|------|------|----------|
| 1 | 懸念 | `vars(t)` を使った save() の実装では `due_date=None` のタスクを保存すると JSON に `"due_date": null` が含まれる。SP-001-002.001 の「due_date 省略方針」を実現するには None フィールドを除外する保存ロジックが必要。設計工程で save() の実装方式を明確にすること | 設計工程（工程6）で対応 |
| 2 | 懸念 | `load()` の `Task(**item)` は due_date キーが辞書に存在しない場合に Task dataclass のデフォルト値に依存する。Task への due_date 追加時にデフォルト値（None）を必ず設定すること。実装順序: models.py → storage.py → cli.py を推奨 | 実装工程（工程9）で対応 |
| 3 | 懸念 | due_date の期限切れ判定（`due_date < today`）では `due_date` が文字列（YYYY-MM-DD）のため、Python の文字列比較が正しく機能するかを確認すること。Python の `"2026-06-13" < "2026-06-14"` は辞書順で正しく動作するが、`datetime.date` 型に変換してから比較するほうが型安全（SP-006-001.002 の推奨実装：`datetime.date.today()`） | 設計工程（工程6）で対応 |
| 4 | 改善案 | SP-006-001.002 備考に「テスト時に日付をモックできるよう today の取得処理を差し替え可能な形で実装することを推奨」とあるが、現行の cli.py には `datetime` の参照が一切ない。新規追加する `overdue` コマンドおよび `list_tasks` の期限切れ判定で `datetime.date.today()` を使う際は、引数または関数分離による DI パターンを採用すること | 設計工程（工程6）で対応 |
| 5 | 情報 | grep未対応パターン（discovery-log.md 参照）: `vars(t)` による暗黙的な due_date シリアライズは grep では追跡できない。storage.py:26 の動作を設計・実装工程で必ず確認すること | 設計工程（工程6）で確認 |
| 6 | 情報 | 既存テスト（test_cli.py）には overdue コマンドのテスト・due_date 対応のテストが存在しない。テスト設計工程（工程11）で新規テストケースを追加すること（バリデーション3段階・OVERDUE 表示・0件メッセージ・フォールバック処理等） | テスト設計工程（工程11）で対応 |
| 7 | 懸念 | `⚠️ 非機能特性の懸念（Section 5.6 参照）`: todo/storage.py:save（vars(t) 自動シリアライズ）— save() の null フィールド出力挙動が SP-001-002.001 の省略方針と不整合となる可能性あり。設計工程で実装方式を確定すること | 設計工程（工程6）で対応 |
| 8 | 懸念 | `⚠️ 非機能特性の懸念（Section 5.6 参照）`: todo/storage.py:load（Task(**item) アンパック）— due_date デフォルト値なしで Task 追加すると既存 JSON 読み込みで TypeError 発生。models.py の変更を最初に行うことで回避可能 | 実装工程（工程9）で対応 |

---

## 10. 変更履歴

| 版数 | 日付 | 変更者 | 変更内容 |
|------|------|--------|----------|
| 1.0 | 2026-06-13 | AI（xddp-specout-agent） | 初版作成 |
| 1.1 | 2026-06-13 | AI（xddp.04.specout） | レビュー指摘修正: §2.A.1 変更後仕様混入削除・§2.A.2 KeyError→TypeError・§5.1 load 影響種別修正・§5.5 models.py テスト可能性修正・§5.6 datetime DI 必須制約追加・§7 overdue 記述整理 |
| 1.2 | 2026-06-13 | AI（xddp.04.specout） | レビュー提案対応: §2.A.3 に overdue コマンドのシーケンス図（新規追加・現行未実装の注記付き）を追加・§4.2 DFD に overdue ノード（点線・《新規追加》注記付き）を追加。最終レビュー指摘対応: ヘッダー版数修正・§2.A.2 変更後サブテーブル削除（現状定義のみに統一）・§11→§10 採番修正 |
