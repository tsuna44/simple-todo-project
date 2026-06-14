# 機能ソースコード対応表

**文書番号：** SPO-CR-001-funcmap  
**対象CR：** CR-001  
**作成日：** 2026-06-13  
**作成者：** AI（xddp-specout-agent）  
**版数：** 1.0

---

> **⚠️ 再実行注意:** 本ファイルは工程4 document mode 再実行時に上書き再生成される。手動修正後に再実行すると変更が失われるため、再実行前に手動修正箇所をバックアップすること。

## 1. 機能ソースコード対応表

> **本ファイルの役割:** SP 項目ごとの現行シグネチャ・呼び出し元数の把握（アーキテクトの方式比較用）。
> 関数の詳細な入出力定義（型定義・制約・前提条件）は統合パスのため `SPO-CR-001.md §2.A` を参照（modules/ 未生成）。
> 「直接呼び出し元数」は Wave 1 発見ユニークファイル数（直接呼び出し元のみ。Wave 2 以降の間接波及は含まない）。

| 機能ID／仕様項目 | リポジトリ | ファイルパス | クラス／関数名 | 現行シグネチャ（概略） | 直接呼び出し元数 | 影響種別 | 行番号 | 備考 |
|----------------|----------|------------|--------------|-------------------|:---:|------|--------|------|
| SP-001-001.001 | todo-cli | todo/cli.py | add | `def add(title: str) -> None` | 1 | 変更必要 | 13 | 現行: `def add(title: str)` → `--due-date` オプション追加が必要。統合パス（module SPO 未生成） |
| SP-001-001.002 | todo-cli | todo/cli.py | add | `def add(title: str) -> None` | 1 | 変更必要 | 13 | SP-001-001.001 と同一関数。3段階バリデーション（パターンマッチ・カレンダー存在・過去日付拒否）を実装。統合パス（module SPO 未生成） |
| SP-001-002.001 | todo-cli | todo/storage.py | save | `save(tasks: list[Task]) -> None` | 2 | 変更必要 | 22 | vars(t) による自動シリアライズにより due_date フィールドが自動的に含まれるが、due_date=None 時の null 出力除外ロジックが必要。統合パス（module SPO 未生成） |
| SP-001-002.001 | todo-cli | todo/models.py | Task | `@dataclass class Task(id: int, title: str, done: bool=False)` | 3 | 変更必要 | 5 | due_date: Optional[str] = None フィールドを追加。統合パス（module SPO 未生成） |
| SP-002-001.001 | todo-cli | todo/cli.py | list_tasks | `def list_tasks() -> None` | 1 | 変更必要 | 23 | 現行: `click.echo(f"[{status}] {t.id}: {t.title}")` → 期限日あり/期限切れで表示フォーマット変更。統合パス（module SPO 未生成） |
| SP-002-001.002 | todo-cli | todo/cli.py | list_tasks | `def list_tasks() -> None` | 1 | 変更必要 | 23 | SP-002-001.001 と同一関数。due_date なしタスクの表示フォーマットは変更しない。統合パス（module SPO 未生成） |
| SP-003-001.001 | todo-cli | todo/cli.py | list_tasks | `def list_tasks() -> None` | 1 | 変更必要 | 23 | SP-002-001.001 と同一関数。期限切れ判定（due_date < today かつ done=False）と [OVERDUE] プレフィックス付与ロジックを追加。統合パス（module SPO 未生成） |
| SP-003-001.001 | todo-cli | （新規作成予定） | overdue | （未実装） | 0(新) | 変更必要（新規） | — | overdue コマンドにも同一の [OVERDUE] プレフィックス付与ルールを適用。SP 新規追加（現行実装なし）。統合パス（module SPO 未生成） |
| SP-003-001.002 | todo-cli | todo/cli.py | list_tasks | `def list_tasks() -> None` | 1 | 変更必要 | 23 | 完了済み（done=True）タスクの [OVERDUE] 除外ロジック。同一関数内で実装。統合パス（module SPO 未生成） |
| SP-003-001.003 | todo-cli | todo/cli.py | list_tasks | `def list_tasks() -> None` | 1 | 変更必要 | 23 | 当日期限（due_date == today）を期限切れ除外するロジック。`due_date < today` の厳密な小なり比較で実現。統合パス（module SPO 未生成） |
| SP-004-001.001 | todo-cli | （新規作成予定） | overdue | （未実装） | 0(新) | 変更必要（新規） | — | SP 新規追加（現行実装なし）。overdue サブコマンドを cli.py に @cli.command() で追加。統合パス（module SPO 未生成） |
| SP-004-001.002 | todo-cli | （新規作成予定） | overdue | （未実装） | 0(新) | 変更必要（新規） | — | SP 新規追加（現行実装なし）。due_date < today かつ done=False の絞り込み条件を実装。統合パス（module SPO 未生成） |
| SP-004-001.003 | todo-cli | （新規作成予定） | overdue | （未実装） | 0(新) | 変更必要（新規） | — | SP 新規追加（現行実装なし）。list_tasks と同一表示フォーマット（[OVERDUE] プレフィックス付与）。統合パス（module SPO 未生成） |
| SP-004-002.001 | todo-cli | （新規作成予定） | overdue | （未実装） | 0(新) | 変更必要（新規） | — | SP 新規追加（現行実装なし）。0件時に「期限切れのタスクはありません。」を標準出力に出力。統合パス（module SPO 未生成） |
| SP-005-001.001 | todo-cli | todo/storage.py | load | `load() -> list[Task]` | 2 | 変更不要（Task 変更前提） | 14 | Task(**item) による辞書アンパックのため、Task dataclass に `due_date: Optional[str] = None` デフォルトを設定することでフォールバックが自動的に機能する。load() 関数本体の変更は不要だが Task（models.py）変更が先行することが前提。統合パス（module SPO 未生成） |
| SP-006-001.001 | todo-cli | todo/models.py | Task | `@dataclass class Task(id: int, title: str, done: bool=False)` | 3 | 変更必要 | 5 | SP-001-002.001 と同一エントリ。due_date フィールドを YYYY-MM-DD 文字列（または None）として追加。統合パス（module SPO 未生成） |
| SP-006-001.002 | todo-cli | todo/cli.py | list_tasks | `def list_tasks() -> None` | 1 | 変更必要 | 23 | datetime.date.today() を使った日付単位比較の実装。overdue コマンドにも同様に適用。統合パス（module SPO 未生成） |
| SP-006-001.002 | todo-cli | （新規作成予定） | overdue | （未実装） | 0(新) | 変更必要（新規） | — | SP 新規追加（現行実装なし）。統合パス（module SPO 未生成） |

---

## 2. 変更履歴

> **⚠️ 本ファイルは工程4 document mode 再実行時に上書き再生成される。** 手動修正後に再実行すると変更が失われるため、再実行前に手動修正箇所をバックアップすること。版数管理は SPO-CR-001.md の変更履歴に委ねる。

| 版数 | 日付 | 変更者 | 変更内容 |
|------|------|--------|----------|
| 1.0 | 2026-06-13 | AI（xddp-specout-agent） | 初版作成 |
