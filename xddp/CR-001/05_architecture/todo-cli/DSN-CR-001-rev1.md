# 方式検討メモ インデックス

**文書番号：** DSN-CR-001  
**対象CR：** CR-001  
**作成日：** 2026-06-13  
**改訂日：** 2026-06-14  
**作成者：** AI（xddp-architect-agent）  
**改訂者：** AI（xddp-design-sync-agent）  
**版数：** 1.1

> **改訂理由 (2026-06-14):** Task dataclass に due_date フィールド（Optional[str]）を追加。storage.py の save() フィルタを `if v` から `if v is not None` に変更（falsy 値保持）。cli.py に _get_today()、_validate_due_date() ヘルパー関数を追加。add コマンドに --due-date オプション追加（バリデーション3段階: 形式/日付/過去日付チェック）。list コマンドの表示ロジック拡張（due_date 表示・OVERDUE 付与）。overdue コマンド新規追加（期限切れ未完了タスク絞り込み表示）。テストを 46件追加（pytest カバレッジ C0/C1 100%）。

---

## 1. 検討概要

| 項目 | 内容 |
|------|------|
| 検討対象 | タスクへの期限管理機能追加（due_date フィールド・バリデーション・OVERDUE 表示・overdue コマンド）の実装方式 |
| 参照資料 | スペックアウト資料 SPO-CR-001 v1.2、変更要求仕様書 CRS-CR-001 v1.5、SPO-CR-001-funcmap |

### 1.1 システム全体への影響コンテキスト

- **関連モジュール・コンポーネント：** 変更は単一リポジトリ・単一モジュール（todo/）内に完結する。影響コンポーネントは `todo/cli.py`（CLIコマンド定義）・`todo/models.py`（Task dataclass）・`todo/storage.py`（JSON 読み書き）の 3 ファイル。`tests/test_cli.py` への新規テスト追加が完了している（テスト 46件追加）。
- **データフローへの影響：** `Task` dataclass に `due_date: Optional[str] = None` フィールドが追加されたことで、`save()` の出力 JSON に `due_date` フィールドが追加される（due_date 設定時のみ）。`load()` は変更不要（`Task(**item)` の辞書アンパックが `due_date=None` デフォルトにより自動フォールバック）。`done`・`delete` コマンドは直接の変更なしだが、save() 経由の JSON 出力内容が変わるため動作確認を実施（テスト TC-901 で確認済み）。
- **既存インターフェース：** `save(tasks: list[Task]) -> None` および `load() -> list[Task]` のシグネチャは変更なし。`add(title: str) -> None` は `add(title: str, due_date: Optional[str]) -> None` に変更（Click デコレータ経由のため CLI インターフェースの後方互換は維持）。`list_tasks()` シグネチャ変更なし。`overdue()` は新規追加。
- **非機能要件との影響：** パフォーマンス影響なし（JSON ファイル全量読み書きは既存方式を踏襲）。ADR-001（コードフォールバックのみ、既存 JSON 変更なし）に準拠。`datetime.date.today()` のテスト可能性（SP-006-001.002・SPO §5.6 必須制約）に対しては `_get_today()` ヘルパー関数の分離（案B）で対応した。テスト全件で `mock.patch("todo.cli._get_today")` による日付差し替えを実施している。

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

**実装確認：** 案B がコードに実装済みであることを以下で確認している。

- `todo/cli.py:16-18` に `_get_today() -> datetime.date` を定義。docstring に `mock.patch("todo.cli._get_today")` による差し替えを明示。
- `todo/cli.py:21-47` に `_validate_due_date(due_date: str) -> None` を定義。docstring に将来の update コマンドへの再利用可能性を明示。
- `todo/storage.py:26-33` で `if v is not None` フィルタを採用（`if v` ではなく `if v is not None`）。

---

## 4. 実装詳細（コードから再生成）

> 本セクションは今回の rev1 で新規追加。実際のコード実装を読んで記述している。

### 4.1 models.py の変更

**ファイル：** `todo/models.py`（全11行）

`Task` dataclass に `due_date: Optional[str] = None` フィールドを追加。`from typing import Optional` のインポートを追加している。フィールド定義順は `id: int`、`title: str`、`done: bool = False`、`due_date: Optional[str] = None` の順。デフォルト値 `None` により、`due_date` フィールドを持たない既存 JSON を `Task(**item)` でアンパックしても `TypeError` が発生しない（SP-005-001.001）。

### 4.2 storage.py の変更

**ファイル：** `todo/storage.py`（全34行）

`save()` 関数内の `json.dump` 呼び出しを変更した。

変更前：
```python
json.dump([vars(t) for t in tasks], f, indent=2, ensure_ascii=False)
```

変更後：
```python
json.dump(
    [{k: v for k, v in vars(t).items() if v is not None} for t in tasks],
    f,
    indent=2,
    ensure_ascii=False,
)
```

フィルタ条件は `if v is not None`（`if v` ではない）。これにより `done=False`（falsy）や `title=""`（falsy）等のフィールドは除外されない（確認項目 #19・#25・#26 でテスト済み）。`load()` 関数（`todo/storage.py:14-19`）は変更なし。`DEFAULT_STORAGE` 定数（`todo/storage.py:6`）・`_storage_path()` 関数（`todo/storage.py:9-11`）も変更なし。

### 4.3 cli.py の変更

**ファイル：** `todo/cli.py`（全133行）

#### 追加インポート

```python
import datetime
import re
from typing import Optional
```

#### _get_today() ヘルパー関数（cli.py:16-18）

```python
def _get_today() -> datetime.date:
    """実行日の datetime.date を返す。テスト時は mock.patch("todo.cli._get_today") で差し替え可能。"""
    return datetime.date.today()
```

`@cli.command()` デコレータを持たないモジュールレベル関数。テスト時は `mock.patch("todo.cli._get_today", return_value=datetime.date(...))` で差し替える。`list_tasks()` および `overdue()` の両関数内で呼び出す。`_validate_due_date()` 内の段階(3)でも間接的に呼び出す。

#### _validate_due_date() ヘルパー関数（cli.py:21-47）

3段階バリデーションを実装する。

| 段階 | 検証内容 | エラーメッセージ |
|------|----------|-----------------|
| (1) | `re.fullmatch(r"\d{4}-\d{2}-\d{2}", due_date)` によるパターンマッチ | `期限日は YYYY-MM-DD 形式で入力してください（例: 2026-06-15）` |
| (2) | `datetime.date.fromisoformat(due_date)` による ValueError キャッチ | `期限日は YYYY-MM-DD 形式で入力してください（例: 2026-06-15）` |
| (3) | `parsed < _get_today()` による過去日付拒否（厳密な小なり比較） | `期限日には本日以降の日付を入力してください（例: 2026-06-15）` |

段階(1)(2) は同一エラーメッセージを使用する（フォーマット不一致とカレンダー存在検証の失敗でメッセージを区別しない設計方針）。エラーメッセージの例示日付 `2026-06-15` は固定文字列（実行時に動的生成しない）。失敗時は `click.ClickException` を raise する。段階(2) で `parsed` を生成し、段階(3) で再利用する。

#### add コマンド（cli.py:50-62）

`@click.option("--due-date", default=None, help="期限日 (YYYY-MM-DD)")` を追加。シグネチャは `add(title: str, due_date: Optional[str]) -> None`。

処理順：
1. `due_date is not None` のとき `_validate_due_date(due_date)` を実行（`load()` より前に実施）
2. `tasks = load()`
3. `new_id = max((t.id for t in tasks), default=0) + 1`
4. `tasks.append(Task(id=new_id, title=title, due_date=due_date))`
5. `save(tasks)`
6. `click.echo(f"Added: [{new_id}] {title}")` — due_date は echo に含めない

#### list_tasks コマンド（cli.py:65-85）

`today = _get_today()` を取得してから各タスクを表示する。3分岐の表示ロジック：

| 条件 | 出力フォーマット |
|------|-----------------|
| `t.due_date is not None` かつ `not t.done` かつ `datetime.date.fromisoformat(t.due_date) < today` | `[OVERDUE] [{status}] {t.id}: {t.title} (due: {t.due_date})` |
| `t.due_date is not None`（上記以外） | `[{status}] {t.id}: {t.title} (due: {t.due_date})` |
| `t.due_date is None` | `[{status}] {t.id}: {t.title}` |

`status` は `"x" if t.done else " "`。空タスク時は `"No tasks."` を出力して return。

#### done コマンド（cli.py:88-99）

変更なし。`due_date` に直接アクセスしないが、`save()` 経由で `due_date` が保持されることをテスト（確認項目 #20）で確認済み。

#### delete コマンド（cli.py:102-111）

変更なし。

#### overdue コマンド（cli.py:114-132）

新規追加。`@cli.command()` デコレータを付与したサブコマンド。

処理順：
1. `tasks = load()`
2. `today = _get_today()`
3. `overdue_tasks` をリスト内包表記で絞り込み（条件：`t.due_date is not None` かつ `not t.done` かつ `datetime.date.fromisoformat(t.due_date) < today`）
4. `overdue_tasks` が空のとき `"期限切れのタスクはありません。"` を出力して return
5. 各タスクを `[OVERDUE] [{status}] {t.id}: {t.title} (due: {t.due_date})` 形式で出力

コード内コメントに「絞り込み条件に done=False が含まれるため status は常に " " になる（仕様内動作）」と明記している（`cli.py:130`）。

### 4.4 tests/test_cli.py のテスト追加

**ファイル：** `todo/tests/test_cli.py`（全622行）

既存の 12件（元: 8件 + test_ids_are_sequential・test_delete_then_add_increments_id 2件 + TC-105/TC-106 補強 2件）に加えて 34件を追加し、合計 46件のテストが存在する。追加テストの内訳：

| グループ | テスト件数 | 対象 |
|---------|-----------|------|
| 確認項目 #1〜#26（CHD-CR-001 §7） | 26件 | due_date 追加・バリデーション・list 表示・overdue コマンド・save() フィルタ・後方互換性・回帰 |
| TC-002 補強・TC-204・TC-901〜TC-905 | 7件 | TSP-CR-001 TC番号対応・境界値・回帰 |
| C1 分岐網羅補完 | 1件 | done コマンドのループ内で id 不一致分岐（94->93）をカバー |

テストでの日付モック方法：`mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 13))` をコンテキストマネージャとして使用。ストレージ分離は全テストで `monkeypatch.setenv("TODO_STORAGE", str(tmp_path / "tasks.json"))` を使用。`runner` フィクスチャは `tmp_path` + `monkeypatch` を組み合わせた共通フィクスチャ（`test_cli.py:10-13`）として定義している。

---

## 5. 変更影響範囲（実装後確認）

> 初版 Section 4 の内容を実装後の事実に更新している。

### 5.1 直接影響ファイル（実装済み）

| 対象 | ファイル／モジュール名 | 変更種別 | 関連SP | 実装状況 |
|------|----------------------|----------|--------|----------|
| CLI コマンド定義（ヘルパー関数 _get_today・_validate_due_date 追加） | `todo/cli.py` | 変更 | SP-006-001.002 | 実装済み（cli.py:16-47） |
| CLI コマンド定義（add の --due-date オプション追加・バリデーション） | `todo/cli.py` | 変更 | SP-001-001.001、SP-001-001.002 | 実装済み（cli.py:50-62） |
| CLI コマンド定義（list_tasks の期限日表示・OVERDUE 判定） | `todo/cli.py` | 変更 | SP-002-001.001、SP-002-001.002、SP-003-001.001、SP-003-001.002、SP-003-001.003 | 実装済み（cli.py:65-85） |
| CLI コマンド定義（overdue 新規サブコマンド追加） | `todo/cli.py` | 追加 | SP-004-001.001、SP-004-001.002、SP-004-001.003、SP-004-002.001 | 実装済み（cli.py:114-132） |
| タスクデータモデル（due_date: Optional[str] = None フィールド追加） | `todo/models.py` | 変更 | SP-001-002.001、SP-005-001.001、SP-006-001.001 | 実装済み（models.py:10） |
| JSON 保存モジュール（due_date=None 時の null フィールド除外ロジック追加） | `todo/storage.py` | 変更 | SP-001-002.001 | 実装済み（storage.py:26-33、`if v is not None` フィルタ） |
| テストコード（overdue コマンド・due_date バリデーション・表示フォーマット・フォールバック処理・回帰テスト） | `tests/test_cli.py` | 追加 | 全SP | 実装済み（46件、C0/C1 100% カバレッジ） |

### 5.2 間接影響ファイル（動作確認済み）

| 対象 | ファイル／モジュール名 | 影響内容 | 確認状況 |
|------|----------------------|----------|----------|
| done コマンド（due_date を変更しないが save() 経由で出力内容が変わる） | `todo/cli.py` | 動作上の問題はないと判断 | テスト確認済み（確認項目 #20・#21・TC-901 で due_date 付きタスクの done 動作を確認） |
| delete コマンド（同上） | `todo/cli.py` | 同上 | テスト確認済み（確認項目 #21・TC-901 で delete 動作を確認） |

---

## 6. 未決事項

> 初版 Section 5 の内容を引き継ぐ。すべて確定済み。

| # | 項目 | 内容 | 対応期限 |
|---|------|------|----------|
| Q1 | 当日の期限切れ判定 | 当日（`due_date == today`）は期限内か期限切れか。**確定方針：期限内（`due_date < today` の厳密な小なり比較）を採用。SP-003-001.003 に反映済み。** コード実装（cli.py:44・79・124）で `< today` を使用していることで確認済み。 | 確定（2026-06-10 起票者確認） |
| Q2 | 既存 JSON データのマイグレーション方針 | 既存 JSON ファイルに `due_date` フィールドが存在しない場合の対応。**確定方針：コードフォールバックのみ（`due_date = None` 扱い）。既存 JSON ファイルへの変更は行わない。SP-005-001.001 に反映済み。** `Task` dataclass の `due_date=None` デフォルト（models.py:10）と `load()` の `Task(**item)` アンパック（storage.py:19）で実現。確認項目 #18・TC-902 でテスト済み。 | 確定（2026-06-10 起票者確認） |
| Q3 | 過去日付の入力バリデーション | タスク追加時に過去の日付（実行日より前の日付）が指定された場合の扱い。**確定方針：選択肢B（過去日付を拒否）を採用。SP-001-001.002 に反映済み（3段階バリデーション）。** `_validate_due_date()` の段階(3)（cli.py:44-47）で `parsed < _get_today()` により実装。確認項目 #5 でテスト済み。 | 確定（2026-06-12 起票者確認） |

---

## 7. 気づき・提案メモ

> 初版 Section 6 の内容を引き継ぎ、実装後の状況を更新している。

| # | 種別 | 内容 | 対応方針 |
|---|------|------|----------|
| 1 | 改善案 | 期限日の更新（`todo update <id> --due-date YYYY-MM-DD`）および期限日のクリア機能は本CRに含まれていないが、設定のみで更新できない UX は不完全と感じる可能性が高い。次回CRでのスコープ化を検討すること | 次回CR |
| 2 | 改善案 | 付記A に記載の「期限日によるソート」は overdue リスト内で期限が近い順を把握したい場合に有用。次回CRバックログとして記録する | 次回CR |
| 3 | 懸念（解消済み） | 「本日」の判定に `datetime.date.today()` を使用するとシステム日付に依存する。`_get_today()` ヘルパー分離（cli.py:16-18）により解消。テスト全件で `mock.patch("todo.cli._get_today")` を活用 | 実装済み（対応完了） |
| 4 | 質問 | 要求書のタイトル「タスクへの期限管理機能追加」には「管理」が含まれるが、今回のスコープは設定・表示・強調・絞り込みのみ。更新・削除（クリア）が含まれないことを起票者と合意することを推奨する | 次回CR |
| 5 | 懸念（解消済み） | `todo list` の既存表示フォーマットについて、スペックアウト調査（SPO-CR-001 §7）で確認済み。現行フォーマット `[{status}] {t.id}: {t.title}` が SP-002-001.001 の Before 記述と一致。CRS への追加修正不要 | スペックアウト確認済み（2026-06-13）、実装確認済み（2026-06-14） |
| 6 | 懸念（解消済み） | `save()` の `vars(t)` 実装により `due_date=None` タスク保存時に JSON へ `"due_date": null` が出力される懸念。`if v is not None` フィルタ（storage.py:29）で解消。確認項目 #1・#25・#26 でテスト済み | 実装済み（対応完了） |
| 7 | 懸念（解消済み） | `done`・`delete` コマンドは due_date を直接参照しないが、Task dataclass への due_date フィールド追加後は save() の出力内容が変わる。確認項目 #20・#21・TC-901 で動作確認済み | 実装済み（対応完了） |
| 8 | 気づき（rev1 追加） | `_validate_due_date()` のコメント（cli.py:27）に「将来の update コマンド追加時（CRS §6 気づき#1）にも再利用可能なヘルパーとして分離している」と明記されており、次回CR での update コマンド実装時に再利用できる設計となっている | 次回CR |

---

## 付記A. スコープ外事項

> **AIフェイルセーフ：** USDM（SR/SP）として起票できなかった除外事項・スコープ外宣言を記録する。
> このセクションが空でない場合、レビュー時に USDM への昇格を検討すること。
> ここに記載された内容は Excel にも出力される。

| # | 対象 | 除外理由 | CR原文 |
|---|------|----------|--------|
| 1 | 期限日によるソート | 今回CRのスコープ外と明記 | 「期限日によるソート」 |
| 2 | 期限前の通知・リマインダー | 今回CRのスコープ外と明記 | 「期限前の通知・リマインダー」 |
| 3 | 繰り返しタスク（recurring tasks） | 今回CRのスコープ外と明記 | 「繰り返しタスク（recurring tasks）」 |

---

## 付記B. 前提条件・実装参考情報

> **AIフェイルセーフ：** USDM（UR/SR/SP）として起票できなかった実装参考情報・前提条件を記録する。
> このセクションが空でない場合、レビュー時に USDM への昇格を検討すること。
> ここに記載された内容は Excel にも出力される。

| # | 種別 | 内容 | CR原文 |
|---|------|------|--------|
| 1 | 前提条件 | 既存の todo-cli には期限設定機能が存在しない（追加機能として実装） | 「現在の todo-cli にはタスクの期限設定機能がない」 |
| 2 | 前提条件 | 期限日は YYYY-MM-DD 形式（ISO 8601 日付）で入力・保存する | 「YYYY-MM-DD 形式」 |
| 3 | 前提条件（解決済み） | Q1確定：当日（`due_date == today`）は期限内（`due_date < today` で判定）。2026-06-10 起票者確認済み | 「Q1: 本日と同日の期限は「期限切れ」か「期限内」か？」 |
| 4 | 前提条件（解決済み） | Q2確定：既存 JSON データの `due_date` フィールド未存在時はコード側フォールバック（`due_date = None` 扱い）のみ実装。既存 JSON ファイルへの変更は行わない。2026-06-10 起票者確認済み | 「Q2: 既存の JSON データに `due_date` フィールドがない場合のマイグレーション方法は？」 |
| 5 | 実装参考情報（rev1 追加） | `_validate_due_date()` が `add` コマンドの Click デコレータではなく関数内で呼び出されているのは、`load()` より前に早期 return させるためのフェイルファスト設計である（cli.py:55-57 のコメント「load() より前に実施」を参照） | （rev1 実装コードから抽出） |

---

## 8. 変更履歴

| 版数 | 日付 | 変更者 | 変更内容 |
|------|------|--------|----------|
| 1.0 | 2026-06-13 | AI（xddp-architect-agent） | 初版作成 |
| 1.1 | 2026-06-14 | AI（xddp-design-sync-agent） | rev1：人によるコード実装を反映。Section 1.1 を実装事実に更新。Section 3 に実装確認を追記。Section 4（実装詳細）を新規追加（models.py・storage.py・cli.py・test_cli.py の各変更を関数シグネチャ・処理順・フォーマット仕様まで記述）。Section 5 を「実装影響範囲（実装後確認）」に更新（実装状況列・確認状況列を追記）。Section 6（未決事項）にコード確認事実を追記。Section 7（気づき）の懸念#3・#6・#7 を「解消済み」に更新、気づき#8 を新規追加。付記B に前提条件#5 を新規追加。 |
| 1.2 | 2026-06-14 | 人レビュー対応 | AIレビュー軽微指摘修正：Section 4.4 既存テスト件数を 10件→12件 に修正（test_ids_are_sequential・test_delete_then_add_increments_id を計上）、追加テスト内訳から TC-105/TC-106 の二重計上を解消して 36件→34件 に修正。Section 4.3 overdue コメント行番号を cli.py:131→cli.py:130 に修正。 |
