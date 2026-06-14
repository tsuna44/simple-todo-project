# 方式検討メモ インデックス

**文書番号：** DSN-CR-001  
**対象CR：** CR-001  
**作成日：** 2026-06-13  
**改訂日：** 2026-06-14  
**作成者：** AI（xddp-architect-agent）  
**改訂者：** AI（xddp-architect-agent）  
**版数：** 1.2

> **改訂理由 (2026-06-14 v1.2):** 既存 DSN ファイル群（approach-A/B、comparison、DSN-CR-001-rev1.md）との整合確認・再生成。
> - Section 1.1「既存インターフェース」の add シグネチャを実装事実（Click デコレータでデフォルト値管理のため Python 関数シグネチャにデフォルト値なし）に合わせて記述を明確化。
> - Section 3「採用方式サマリー」に実装確認（案B が実装済み）の旨を追記。
> - Section 4 の変更履歴を追記。
> - comparison.md との整合確認（v1.1 時点の指摘#5: SP-006-001.002 の list_tasks エントリ欠落を comparison.md §5.1 で修正済み）。
> - approach-A.md・approach-B.md は詳細図・実装イメージ含め整合確認済み（変更なし）。

---

## 1. 検討概要

| 項目 | 内容 |
|------|------|
| 検討対象 | タスクへの期限管理機能追加（due_date フィールド・バリデーション・OVERDUE 表示・overdue コマンド）の実装方式 |
| 参照資料 | スペックアウト資料 SPO-CR-001 v1.2、変更要求仕様書 CRS-CR-001 v1.5、SPO-CR-001-funcmap |

### 1.1 システム全体への影響コンテキスト

- **関連モジュール・コンポーネント：** 変更は単一リポジトリ・単一モジュール（todo/）内に完結する。影響コンポーネントは `todo/cli.py`（CLIコマンド定義）・`todo/models.py`（Task dataclass）・`todo/storage.py`（JSON 読み書き）の 3 ファイル。`tests/test_cli.py` への新規テスト追加が必要（テスト設計工程で対応）。実装後は 34件を追加して合計 46件のテストが存在する。
- **データフローへの影響：** `Task` dataclass に `due_date: Optional[str] = None` フィールドが追加されることで、`save()` の出力 JSON に `due_date` フィールドが追加される（due_date 設定時のみ、`if v is not None` フィルタにより None 時は省略）。`load()` は変更不要（Task(**item) の辞書アンパックが `due_date=None` デフォルトにより自動フォールバック）。`done`・`delete` コマンドは直接の変更なしだが、save() 経由の JSON 出力内容が変わるため動作確認を推奨（SPO §5.2）。
- **既存インターフェース：** `save(tasks: list[Task]) -> None` および `load() -> list[Task]` のシグネチャは変更なし。`add(title: str) -> None` は `add(title: str, due_date: Optional[str]) -> None` に変更（デフォルト値は Click デコレータ `@click.option("--due-date", default=None, ...)` で管理するため Python 関数シグネチャにはデフォルト値を持たせない実装。CLI インターフェースの後方互換は維持）。`list_tasks()` シグネチャ変更なし。`overdue()` は新規追加。
- **非機能要件との影響：** パフォーマンス影響なし（JSON ファイル全量読み書きは既存方式を踏襲）。ADR-001（コードフォールバックのみ、既存 JSON 変更なし）に準拠。`datetime.date.today()` のテスト可能性（SP-006-001.002・SPO §5.6 必須制約）が設計の主要関心事であり、採用案B の `_get_today()` ヘルパー分離により対応する。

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

---

## 2. 実装方式一覧

| 案 | ファイル | 概要 | 影響ファイル数 |
|---|---|---|---|
| 案A | [DSN-CR-001-approach-A.md](./DSN-CR-001-approach-A.md) | cli.py インライン today 取得 + save() フィルタ方式。`datetime.date.today()` を list_tasks・overdue 各関数にインライン埋め込み。バリデーションロジックも add 関数内にインライン記述 | 3件（+ tests/）|
| 案B | [DSN-CR-001-approach-B.md](./DSN-CR-001-approach-B.md) | today 取得関数分離 + save() フィルタ方式。`_get_today()` ヘルパーで today 取得を一元化し、`mock.patch` によるテスト容易性を確保。`_validate_due_date()` ヘルパーでバリデーション再利用性を確保 | 3件（+ tests/）|

## 3. 比較・採用方式

→ [DSN-CR-001-comparison.md](./DSN-CR-001-comparison.md)

**採用方式（サマリー）：** 案B（today 取得関数分離 + save() フィルタ方式）

SPO §5.6 の「必須制約」（datetime.date.today() のテスト可能性確保）への直接対応と、当日境界値テスト（SP-003-001.003）の実装容易性が決め手。影響ファイル数・実装規模は案A と同等。

**実装状況：** 案B は実装済み（2026-06-14 人によるコード実装完了確認。詳細は DSN-CR-001-rev1.md 参照）。

- `todo/cli.py:16-18` に `_get_today() -> datetime.date` を定義。
- `todo/cli.py:21-47` に `_validate_due_date(due_date: str) -> None` を定義。
- `todo/storage.py:26-33` で `if v is not None` フィルタを採用。
- テスト 34件追加、合計 46件（C0/C1 100% カバレッジ）。

---

## 4. 変更履歴

| 版数 | 日付 | 変更者 | 変更内容 |
|------|------|--------|----------|
| 1.0 | 2026-06-13 | AI（xddp-architect-agent） | 初版作成 |
| 1.1 | 2026-06-14 | AI（xddp-design-sync-agent） | DSN-CR-001-rev1.md として別ファイル生成（実装後の詳細記録）。本ファイルは初版のまま |
| 1.2 | 2026-06-14 | AI（xddp-architect-agent） | 再生成・整合確認。Section 1.1 のシグネチャ記述を実装事実（Clickデコレータでデフォルト値管理）に合わせて明確化。Section 3 に実装確認・状況を追記。comparison.md §5.1 の list_tasks エントリへの SP-006-001.002 追記を反映確認。approach-A/B の整合確認（変更なし） |
