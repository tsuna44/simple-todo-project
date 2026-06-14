---
version: "1.0.0"
last-updated-cr: "CR-001"
last-verified-cr: "CR-001"
source: spo
module: "todo"
repo: "todo-cli"
---

# モジュール仕様書 — todo

**リポジトリ:** todo-cli  
**モジュール:** todo  
**最終更新CR:** CR-001  

---

## 1. 文書概要

| 項目 | 内容 |
|---|---|
| 対象モジュール | todo |
| リポジトリ | todo-cli |
| ディレクトリ | todo/ |
| 構成ファイル | cli.py・models.py・storage.py |
| バージョン | 1.0.0 |

---

## 2. モジュール概要

`todo/` は `todo-cli` リポジトリ唯一のモジュールであり、タスク管理CLI全機能を提供する。
CR-001 にてタスクへの期限日管理機能（`--due-date` オプション・`overdue` コマンド）が追加された。

| ファイル | 役割 |
|---|---|
| `cli.py` | Click によるCLIコマンド定義。5コマンド（add・list・done・delete・overdue）と2プライベートヘルパー（_get_today・_validate_due_date）を含む |
| `models.py` | `Task` データクラス定義（id・title・done・due_date） |
| `storage.py` | JSON ファイルへのタスクデータ読み書き（load・save・_storage_path） |

---

## 3. 提供インタフェース（公開 API）

### CLIコマンド

| コマンド | Python 関数 | シグネチャ | 説明 |
|---|---|---|---|
| `todo add <title>` | `add` | `(title: str, due_date: Optional[str] = None) -> None` | タスクを追加する。`--due-date YYYY-MM-DD` で期限日を設定可能 |
| `todo list` | `list_tasks` | `() -> None` | 全タスクを一覧表示する。期限日・OVERDUE ステータスを含む |
| `todo done <id>` | `done` | `(task_id: int) -> None` | 指定 ID のタスクを完了にする |
| `todo delete <id>` | `delete` | `(task_id: int) -> None` | 指定 ID のタスクを削除する |
| `todo overdue` | `overdue` | `() -> None` | 期限切れタスク（`due_date < today` かつ `done=False`）のみを表示する。0件時は `期限切れのタスクはありません。` を標準出力に出力する（SP-004-002.001） |

### ストレージ関数（`storage.py`）

| 関数 | シグネチャ | 説明 |
|---|---|---|
| `load` | `() -> list[Task]` | JSON から全タスクを読み込む。ファイル不在時は空リストを返す |
| `save` | `(tasks: list[Task]) -> None` | 全タスクを JSON に上書き保存する。`None` フィールドは JSON に出力しない |

### データクラス（`models.py`）

| クラス | フィールド定義 |
|---|---|
| `Task` | `id: int, title: str, done: bool = False, due_date: Optional[str] = None` |

### プライベートヘルパー（`cli.py`、外部公開インタフェースではない）

| 関数 | シグネチャ | 説明 |
|---|---|---|
| `_get_today` | `() -> datetime.date` | 現在の日付を返す。`mock.patch("todo.cli._get_today")` でテスト時に差し替え可能（SP-006-001.002） |
| `_validate_due_date` | `(due_date: str) -> None` | 3段階バリデーション（パターンマッチ・カレンダー存在・過去日付拒否）。失敗時は `click.ClickException` を raise |

---

## 4. 依存関係

| 依存先 | 種別 | 用途 |
|---|---|---|
| `click` | 外部ライブラリ | CLIフレームワーク（コマンド定義・オプション解析・エラー出力） |
| `datetime` | 標準ライブラリ | 今日の日付取得（`datetime.date.today()`）・日付パース（`fromisoformat()`） |
| `re` | 標準ライブラリ | YYYY-MM-DD フォーマット検証（`re.fullmatch`） |
| `json` | 標準ライブラリ | タスクデータのシリアライズ・デシリアライズ |
| `pathlib.Path` | 標準ライブラリ | ストレージパス解決 |
| `typing.Optional` | 標準ライブラリ | 型アノテーション（`due_date: Optional[str]`） |
| `os` | 標準ライブラリ | `TODO_STORAGE` 環境変数の読み取り |

---

## 5. データ仕様

### Task データクラス（CR-001 適用後）

| フィールド名 | 型 | 必須 | デフォルト | 説明・値域 |
|---|---|---|---|---|
| `id` | `int` | ○ | なし | タスク一意識別子。追加時に `max(id)+1` で採番 |
| `title` | `str` | ○ | なし | タスクのタイトル文字列 |
| `done` | `bool` | × | `False` | 完了フラグ。`done` コマンドで `True` に更新 |
| `due_date` | `Optional[str]` | × | `None` | 期限日（YYYY-MM-DD 形式の文字列）または `None`。時刻情報を含まない |

### JSON スキーマ（tasks.json エントリ）

期限日ありタスク:
```json
{"id": 1, "title": "タスク名", "done": false, "due_date": "2026-06-15"}
```

期限日なしタスク（`due_date` キーを省略）:
```json
{"id": 1, "title": "タスク名", "done": false}
```

**ストレージパス:** `~/.todo-cli/tasks.json`（`TODO_STORAGE` 環境変数で上書き可能）

---

## 6. 制約・非機能要件

| 種別 | 内容 |
|---|---|
| 後方互換性 | `due_date` フィールドのない既存 JSON は `due_date=None` としてフォールバック読み込みされる。マイグレーション不要（SP-005-001.001） |
| 日付形式 | 期限日は YYYY-MM-DD 形式（ISO 8601）のみ受け付ける（SP-006-001.001） |
| テスト可能性 | `_get_today()` ヘルパーにより `datetime.date.today()` をモック可能。当日境界値テストに必須（SP-006-001.002・SPO §5.6 必須制約） |
| ストレージ方式 | 非アトミック書き込み（上書き保存）。全タスクを毎回全量書き込む |
| None フィールド除外 | `save()` は `if v is not None` フィルタにより `due_date=None` を JSON に出力しない。`done=False`・空文字列等の falsy 値は除外されない（SP-001-002.001） |

---

## 7. エラー処理

| エラー条件 | エラーメッセージ | 処理方法 |
|---|---|---|
| `--due-date` の形式不正（YYYY-MM-DD 以外） | `期限日は YYYY-MM-DD 形式で入力してください（例: 2026-06-15）` | `click.ClickException` を raise。タスクを追加しない |
| 存在しない日付（例: `2026-02-30`） | `期限日は YYYY-MM-DD 形式で入力してください（例: 2026-06-15）` | 同上 |
| 過去の日付（実行日より前） | `期限日には本日以降の日付を入力してください（例: 2026-06-15）` | 同上 |
| タスク ID 不存在（done/delete） | `Task {task_id} not found.` | `click.ClickException` を raise |
| ストレージファイル不在（load） | なし（エラーなし） | 空リストを返して正常終了 |

---

## 8. 気づき・提案メモ

| # | 種別 | 内容 | 対応方針 |
|---|------|------|----------|
| 1 | 設計意図 | `_get_today()` は1行の thin wrapper 関数だが、SPO §5.6「必須制約」への対応として分離。テスト時に `mock.patch("todo.cli._get_today")` で当日日付を固定し境界値テストを確実に実施できる（SP-006-001.002） | 情報記録のみ |
| 2 | 設計意図 | `save()` の `if v is not None` フィルタは `done=False`・空文字列等の falsy 値を除外しない。`if v` との違いを実装コメントに明記すること（CHD §8 気づき#3） | 実装工程で対応済み |
| 3 | 将来CR | `_validate_due_date()` は現時点で `add` のみから呼ばれるが、将来の `update` コマンド（CRS §6 気づき#1）での再利用を意図した分離設計 | 次回CR |

---

## 9. 関連ドキュメント

- [構造図（クラス図・データ構造）](structure.md)
- [状態遷移図](state-machine.md)
- [モジュール内シーケンス図](sequences/main-seq.md)
- [概要アーキテクチャ図](../overview/architecture.md)
- [データフロー図](../overview/dfd.md)

---

## 10. 変更履歴

| バージョン | CR | 日付 | 変更内容 |
|---|---|---|---|
| 1.0.0 | CR-001 | 2026-06-14 | 初版作成（SPO-CR-001 + CHD-CR-001 から生成）。Task に `due_date` フィールド追加・`add` コマンドに `--due-date` オプション追加・`list_tasks` に期限日表示と OVERDUE 判定追加・`overdue` コマンド新規追加・`_get_today()` / `_validate_due_date()` ヘルパー追加・`save()` に None フィールド除外フィルタ追加 |
