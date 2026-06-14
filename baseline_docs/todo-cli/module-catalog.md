# モジュールカタログ — todo-cli

**リポジトリ：** todo-cli（`todo-cli/`）  
**生成日：** 2026-06-13  
**生成スキル：** /xddp.codemap  
**言語：** Python 3.10+（Click 8.0、setuptools）

> **更新方法：** `/xddp.codemap todo-cli` を再実行すると上書き再生成される。手動修正後に再実行すると変更が失われる。  
> **モジュール数：** 3 モジュール（`tests/` は除外）

---

## 1. モジュール依存グラフ

```mermaid
graph LR
  cli["todo/cli.py\n(CLIエントリポイント)"]
  models["todo/models.py\n(データモデル)"]
  storage["todo/storage.py\n(JSON永続化)"]

  cli --> models
  cli --> storage
  storage --> models
```

---

## 2. モジュール一覧

### todo/cli.py — CLIコマンド定義（エントリポイント）

- **ディレクトリ：** `todo-cli/todo/cli.py`
- **エントリポイント：** `cli`（Click グループ）
- **主要シンボル：** `cli`, `add`, `list_tasks`, `done`, `delete`
- **依存先モジュール：** `todo/models.py`（Task）、`todo/storage.py`（load, save）
- **被依存元モジュール：** なし（`pyproject.toml` の `[project.scripts]` から直接呼び出し）
- **外部依存：** `click>=8.0`
- **役割：** `todo add`・`todo list`・`todo done`・`todo delete` の各サブコマンドを Click で定義する。タスクのロード・保存・表示ロジックを `storage` / `models` に委譲する。

---

### todo/models.py — タスクデータモデル

- **ディレクトリ：** `todo-cli/todo/models.py`
- **エントリポイント：** `Task`（dataclass）
- **主要シンボル：** `Task`
- **依存先モジュール：** なし
- **被依存元モジュール：** `todo/cli.py`、`todo/storage.py`
- **外部依存：** なし（標準ライブラリ `dataclasses` のみ）
- **役割：** タスクを表すデータクラス `Task(id: int, title: str, done: bool = False)` を定義する。ビジネスロジックを持たない純粋なデータ定義。

---

### todo/storage.py — JSON永続化層

- **ディレクトリ：** `todo-cli/todo/storage.py`
- **エントリポイント：** `load`, `save`
- **主要シンボル：** `load`, `save`, `_storage_path`, `DEFAULT_STORAGE`
- **依存先モジュール：** `todo/models.py`（Task）
- **被依存元モジュール：** `todo/cli.py`
- **外部依存：** 標準ライブラリ（`json`, `os`, `pathlib`）
- **役割：** タスクを `~/.todo-cli/tasks.json`（または `TODO_STORAGE` 環境変数で上書き可能）に保存・読み込みする。`load()` が `list[Task]` を返し、`save()` が `list[Task]` を JSON に書き出す。

---

## 3. シンボル索引

> specout の BFS 優先度計算でシンボル→モジュール逆引きに使用する。

| シンボル名 | モジュールファイル |
|---|---|
| `cli` | `todo/cli.py` |
| `add` | `todo/cli.py` |
| `list_tasks` | `todo/cli.py` |
| `done` | `todo/cli.py` |
| `delete` | `todo/cli.py` |
| `Task` | `todo/models.py` |
| `load` | `todo/storage.py` |
| `save` | `todo/storage.py` |
| `_storage_path` | `todo/storage.py` |
| `DEFAULT_STORAGE` | `todo/storage.py` |

---

## 4. テスト構成（参考）

> `tests/` は SPECOUT_EXCLUDE_PATTERNS により調査対象外。SPO・TSP 作成時の参考情報として記録。

| ファイル | テスト対象 | テストケース数 |
|---|---|---|
| `tests/test_cli.py` | `todo/cli.py`（全コマンド） | 10件（add, list, done, delete, ID採番等） |

テストフレームワーク: **pytest**（`pyproject.toml [tool.pytest.ini_options]` で設定）  
カバレッジ計測: **coverage.py**（`branch=true`、対象 `todo/`）

---

## 5. 変更履歴

| 日付 | 変更内容 |
|------|----------|
| 2026-06-13 | 初版生成（/xddp.codemap） |
