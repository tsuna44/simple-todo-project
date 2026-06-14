# Discovery Log — CR-001 / todo-cli

## 探索設定
- 開始日時: 2026-06-13
- 検索ツール: rg（ripgrep）
- 検索対象: プロダクションコードのみ（`todo-cli/todo/` 配下）
- 除外パターン: tests/,test/,__tests__/,spec/,specs/,__mocks__/,fixtures/,vendor/,node_modules/,.venv/
- 検索拡張子: .py
- 最大波数: 10
- ⚠️ MEDIUM スコープ限定の既知制約: `param[MEDIUM:filepath]` は指定ファイル内のみ検索する。
  同スコープ外でインポート・再利用されている同名シンボルは検出されない。
  MEDIUM ヒットファイルが他ファイルへ公開 API としてエクスポートしている場合は手動確認すること。
- 初期シンボル（Wave 0）:
  - `due_date`（新規追加フィールド — SP-001-002.001, SP-005-001.001 等）
  - `self\.due_date`（インスタンス属性参照パターン）
  - `add`（CLIコマンド — SP-001-001.001, SP-001-001.002）
  - `list_tasks`（CLIコマンド — SP-002-001.001）
  - `overdue`（新規追加コマンド — SP-004-001.001。現行コードに未存在）
  - `Task`（データモデルクラス — due_date フィールド追加対象）
  - `load`（storage.py — SP-005-001.001 フォールバック処理）
  - `save`（storage.py — SP-001-002.001 due_date 保存）
- 変更対象種別: 変数（due_date フィールド）, 構造体/クラス（Task）, 関数/メソッド（add, list_tasks, overdue, load, save）

## grep未対応パターン（手動確認必要）
| パターン種別 | 根拠（CRS/コードより） | 確認状況 |
|---|---|---|
| デストラクチャリング/辞書アクセス | SP-005-001.001 備考: `task.get("due_date", None)` — 辞書の `.get()` パターンは grep の `\bdue_date\b` で一部追跡可能だが、辞書キーとしての使用は文字列リテラル `"due_date"` として現れる可能性があり追跡が不完全 | ⬜ 現行コードで `due_date` は未実装のため現時点では不要。実装後に確認推奨 |
| 設定・DI経由 | SP-006-001.002 備考: `datetime.date.today()` の依存性注入設計ヒントあり。テスト時の日付モック実装方法により DI 経由の参照が発生する可能性 | ⬜ 実装後に確認推奨 |
| `vars(t)` による辞書変換 | storage.py:26 `json.dump([vars(t) for t in tasks], ...)` — `due_date` フィールドを Task に追加した場合、`vars(t)` が自動的に `due_date` を含む辞書を生成する（明示的な `due_date` 参照なし）。grep では追跡不可 | ⬜ 設計上重要な依存。storage.py:26 の `vars(t)` 動作に注意が必要 |

---

## Wave 0
**検索パターン（複合）:** `\b(due_date|self\.due_date|add|list_tasks|overdue|Task|load|save)\b`
**除外:** tests/,test/,__tests__/,spec/,specs/,__mocks__/,fixtures/,vendor/,node_modules/,.venv/
**対象ディレクトリ:** `todo-cli/todo/`

| ファイル | 行 | マッチ内容 | 含む関数/クラス | 伝播種別 | 確信度 | Wave 1 追加シンボル |
|---|---|---|---|---|---|---|
| todo/storage.py | 4 | `from .models import Task` | モジュールレベル（import） | 制御フロー | HIGH | `Task`（visited済） |
| todo/storage.py | 14 | `def load() -> list[Task]:` | `load()` 定義 | 制御フロー | HIGH | `load`, `Task` |
| todo/storage.py | 19 | `return [Task(**item) for item in json.load(f)]` | `load()` | データフロー | HIGH | `Task`（visited済） |
| todo/storage.py | 22 | `def save(tasks: list[Task]) -> None:` | `save()` 定義 | 制御フロー | HIGH | `save`, `Task` |
| todo/cli.py | 2 | `from .models import Task` | モジュールレベル（import） | 制御フロー | HIGH | `Task`（visited済） |
| todo/cli.py | 3 | `from .storage import load, save` | モジュールレベル（import） | 制御フロー | HIGH | `load`, `save`（visited済） |
| todo/cli.py | 13 | `def add(title: str):` | `add()` 定義 | 制御フロー | HIGH | `add` |
| todo/cli.py | 15 | `tasks = load()` | `add()` | データフロー（戻り値代入） | HIGH | `tasks` |
| todo/cli.py | 17 | `tasks.append(Task(id=new_id, title=title))` | `add()` | データフロー | HIGH | `Task`（visited済） |
| todo/cli.py | 18 | `save(tasks)` | `add()` | 引数伝播 | HIGH | — |
| todo/cli.py | 23 | `def list_tasks():` | `list_tasks()` 定義 | 制御フロー | HIGH | `list_tasks` |
| todo/cli.py | 25 | `tasks = load()` | `list_tasks()` | データフロー（戻り値代入） | HIGH | `tasks`（visited済） |
| todo/cli.py | 38 | `tasks = load()` | `done()` | データフロー（戻り値代入） | HIGH | `tasks`（visited済） |
| todo/cli.py | 42 | `save(tasks)` | `done()` | 引数伝播 | HIGH | — |
| todo/cli.py | 52 | `tasks = load()` | `delete()` | データフロー（戻り値代入） | HIGH | `tasks`（visited済） |
| todo/cli.py | 56 | `save(new_tasks)` | `delete()` | 引数伝播 | HIGH | — |
| todo/models.py | 5 | `class Task:` | `Task` クラス定義 | 制御フロー | HIGH | `Task`（visited済） |

**注記:** `due_date`, `self.due_date`, `overdue` は現行コードに存在しない（新規追加シンボル）。
→ Wave 1 frontier: `add`[HIGH], `list_tasks`[HIGH], `done`[HIGH], `delete`[HIGH], `load`[HIGH], `save`[HIGH], `Task`[HIGH], `tasks`[HIGH]

---

## Wave 1
**検索パターン（複合）:** `\b(add|list_tasks|done|delete|load|save|Task|tasks)\b`
**除外:** tests/,test/,__tests__/,spec/,specs/,__mocks__/,fixtures/,vendor/,node_modules/,.venv/
**対象ディレクトリ:** `todo-cli/todo/`

| ファイル | 行 | マッチ内容 | 含む関数/クラス | 伝播種別 | 確信度 | Wave 2 追加シンボル |
|---|---|---|---|---|---|---|
| todo/storage.py | 6 | `DEFAULT_STORAGE = Path.home() / ".todo-cli" / "tasks.json"` | モジュールレベル | コメント/文字列（文字列リテラル内） | — | なし |
| todo/storage.py | 14 | `def load() -> list[Task]:` | `load()` 定義 | 制御フロー | HIGH | visited済 |
| todo/storage.py | 19 | `return [Task(**item) for item in json.load(f)]` | `load()` | データフロー | HIGH | visited済 |
| todo/storage.py | 22 | `def save(tasks: list[Task]) -> None:` | `save()` 定義 | 制御フロー | HIGH | visited済 |
| todo/storage.py | 26 | `json.dump([vars(t) for t in tasks], f, indent=2, ...)` | `save()` | イテレーション | HIGH | `t` |
| todo/cli.py | 2 | `from .models import Task` | モジュールレベル | 制御フロー | HIGH | visited済 |
| todo/cli.py | 3 | `from .storage import load, save` | モジュールレベル | 制御フロー | HIGH | visited済 |
| todo/cli.py | 13 | `def add(title: str):` | `add()` 定義 | 制御フロー | HIGH | visited済 |
| todo/cli.py | 15 | `tasks = load()` | `add()` | データフロー（戻り値代入） | HIGH | visited済 |
| todo/cli.py | 16 | `new_id = max((t.id for t in tasks), default=0) + 1` | `add()` | イテレーション | HIGH | `t`, `new_id` |
| todo/cli.py | 17 | `tasks.append(Task(id=new_id, title=title))` | `add()` | データフロー | HIGH | visited済 |
| todo/cli.py | 18 | `save(tasks)` | `add()` | 引数伝播 | HIGH | visited済 |
| todo/cli.py | 23 | `def list_tasks():` | `list_tasks()` 定義 | 制御フロー | HIGH | visited済 |
| todo/cli.py | 25 | `tasks = load()` | `list_tasks()` | データフロー | HIGH | visited済 |
| todo/cli.py | 26 | `if not tasks:` | `list_tasks()` | 制御フロー | HIGH | visited済 |
| todo/cli.py | 29 | `for t in tasks:` | `list_tasks()` | イテレーション | HIGH | `t` |
| todo/cli.py | 30 | `status = "x" if t.done else " "` | `list_tasks()` | データフロー | HIGH | `t\.done`, `status` |
| todo/cli.py | 36 | `def done(task_id: int):` | `done()` 定義 | 制御フロー | HIGH | visited済 |
| todo/cli.py | 38 | `tasks = load()` | `done()` | データフロー | HIGH | visited済 |
| todo/cli.py | 39 | `for t in tasks:` | `done()` | イテレーション | HIGH | `t` |
| todo/cli.py | 41 | `t.done = True` | `done()` | データフロー | HIGH | `t\.done` |
| todo/cli.py | 42 | `save(tasks)` | `done()` | 引数伝播 | HIGH | visited済 |
| todo/cli.py | 50 | `def delete(task_id: int):` | `delete()` 定義 | 制御フロー | HIGH | visited済 |
| todo/cli.py | 52 | `tasks = load()` | `delete()` | データフロー | HIGH | visited済 |
| todo/cli.py | 53 | `new_tasks = [t for t in tasks if t.id != task_id]` | `delete()` | データフロー | HIGH | `new_tasks`, `t` |
| todo/cli.py | 54 | `if len(new_tasks) == len(tasks):` | `delete()` | 制御フロー | HIGH | `new_tasks`（visited済） |
| todo/cli.py | 56 | `save(new_tasks)` | `delete()` | 引数伝播 | HIGH | visited済 |
| todo/models.py | 5 | `class Task:` | `Task` クラス定義 | 制御フロー | HIGH | visited済 |
| todo/models.py | 8 | `done: bool = False` | `Task` クラス | データフロー（フィールド） | HIGH | `done`（visited済） |

→ Wave 2 frontier: `t`[HIGH], `new_tasks`[HIGH], `t\.done`[HIGH], `status`[HIGH], `new_id`[HIGH]
  ※ `t`, `new_tasks`, `status`, `new_id` はすべて cli.py 内のローカル変数。外部への伝播なし予測。

---

## Wave 2
**検索パターン（複合）:** `\b(new_tasks|status|new_id)\b` + `\bt\.done\b`
**除外:** tests/,test/,__tests__/,spec/,specs/,__mocks__/,fixtures/,vendor/,node_modules/,.venv/
**対象ディレクトリ:** `todo-cli/todo/`

| ファイル | 行 | マッチ内容 | 含む関数/クラス | 伝播種別 | 確信度 | Wave 3 追加シンボル |
|---|---|---|---|---|---|---|
| todo/cli.py | 30 | `status = "x" if t.done else " "` | `list_tasks()` | データフロー | HIGH | visited済 |
| todo/cli.py | 31 | `click.echo(f"[{status}] {t.id}: {t.title}")` | `list_tasks()` | 制御フロー | HIGH | — （click.echo は外部ライブラリ） |
| todo/cli.py | 41 | `t.done = True` | `done()` | データフロー | HIGH | visited済 |
| todo/cli.py | 53 | `new_tasks = [t for t in tasks if t.id != task_id]` | `delete()` | データフロー | HIGH | visited済 |
| todo/cli.py | 54 | `if len(new_tasks) == len(tasks):` | `delete()` | 制御フロー | HIGH | visited済 |
| todo/cli.py | 56 | `save(new_tasks)` | `delete()` | 引数伝播 | HIGH | visited済 |

→ Wave 3 frontier: 空。新規発見なし。探索終了。

---

## 高ノイズシンボル（上限超過のため波及停止）
| シンボル | 発見波 | 発見ファイル数 | 備考 |
|---|---|---|---|
| （なし） | | | |

## 同名 MEDIUM シンボル・異スコープ重複ログ（発生時のみ記録）
| Wave | シンボル | 検出スコープ一覧 | ケース | 処置 |
|---|---|---|---|---|
| （なし） | | | | |

---

## 確定した波及ファイル一覧（Documentation チェックリスト）
| ファイル | 発見波 | 最高確信度 | ドキュメント化 |
|---|---|---|---|
| todo/cli.py | Wave 0 | HIGH | ✅ 済（SPO-CR-001.md §2.A, §5） |
| todo/models.py | Wave 0 | HIGH | ✅ 済（SPO-CR-001.md §2.A, §5） |
| todo/storage.py | Wave 0 | HIGH | ✅ 済（SPO-CR-001.md §2.A, §5） |

---
（以下は Phase 2 完了後に追記）

## 検証スイープ結果
実行日時: 2026-06-13

⚠️ **限界事項**: このスイープはファイル単位の漏れを検出します。伝播パスの正しさは保証しません。

| シンボル | grep ヒット（プロダクションコード） | SPO 記録 | 状態 |
|---|---|---|---|
| due_date | ヒットなし（現行未実装。新規追加対象） | SPO §5.1 に記録済み | 検証完了 |
| add | todo/cli.py（L13, L17, L18） | SPO §5.1 に記録済み | 検証完了 |
| list_tasks | todo/cli.py（L23, L25, L29） | SPO §5.1 に記録済み | 検証完了 |
| overdue | ヒットなし（現行未実装。新規追加対象） | SPO §5.1 に記録済み（新規） | 検証完了 |
| Task | todo/cli.py・todo/storage.py・todo/models.py | SPO §5.1 に記録済み | 検証完了 |
| load | todo/cli.py・todo/storage.py | SPO §5.1 に記録済み | 検証完了 |
| save | todo/cli.py・todo/storage.py | SPO §5.1 に記録済み | 検証完了 |
| done | todo/cli.py（L36, L41, L42）・todo/models.py（L8） | SPO §5.2 に記録済み（間接影響） | 検証完了 |
| delete | todo/cli.py（L50, L53, L54, L56） | SPO §5.2 に記録済み（間接影響） | 検証完了 |

**結論: 未記録ヒットなし。検証完了。**
全 grep ヒットは確定ファイル一覧の 3 ファイル（todo/cli.py・todo/models.py・todo/storage.py）内のみ。
