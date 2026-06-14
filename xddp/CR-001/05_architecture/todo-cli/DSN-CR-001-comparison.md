# 方式比較・採用方式

**文書番号：** DSN-CR-001-comparison  
**親文書：** [DSN-CR-001.md](./DSN-CR-001.md)  
**作成日：** 2026-06-13  
**作成者：** AI（xddp-architect-agent）  
**版数：** 1.3

---

## 3. 方式比較（QCD）

> ◎ 優秀 ／ ○ 良好 ／ △ 許容 ／ ✕ 問題あり

### Q：品質

| 評価観点 | 案A | 案B | 重み | 根拠 |
|----------|-----|-----|------|------|
| 既存システムとの整合性 | ◎ | ◎ | 高 | 両案ともモジュール構成・命名規約・ADR-001（コードフォールバック）に準拠。シグネチャ変更は add() のオプション追加のみ。既存 save()/load() シグネチャを維持 |
| 保守性・可読性 | ○ | ◎ | 高 | 案B は `_get_today()` / `_validate_due_date()` ヘルパーにより各コマンド関数がよりシンプル。案A は today 取得と バリデーションがインラインのため将来の重複が生じやすい |
| テスト容易性 | △ | ◎ | 高 | 案A: `datetime.date.today()` がインライン呼び出しのため、境界値テスト（当日判定: SP-003-001.003）に `mock.patch("todo.cli.datetime")` が必要（モック対象が datetime モジュール全体になりやすく副作用リスクあり）。案B: `mock.patch("todo.cli._get_today")` 一箇所で当日日付を完全制御可能。SPO §5.6「必須制約」に直接対応 |
| 拡張性・柔軟性 | △ | ○ | 中 | 案A: update コマンド追加時にバリデーションロジックをコピーする必要あり。案B: `_validate_due_date()` ヘルパーを再利用可能 |
| セキュリティ・信頼性 | ○ | ○ | 高 | 両案ともバリデーション3段階（パターンマッチ・カレンダー存在検証・過去日付検証）を実装。`click.ClickException` による一貫したエラーハンドリング（ルールブック「CLIエラーは click.ClickException を raise」準拠） |

### C：コスト

| 評価観点 | 案A | 案B | 重み | 根拠 |
|----------|-----|-----|------|------|
| 実装工数（影響ファイル数） | ◎ | ○ | 高 | 両案とも影響ファイル数は同一（3件 + tests/）。案B はヘルパー関数2本の追加コード（+15〜20行）が余分にかかる |
| 既存コードへの影響範囲 | ◎ | ◎ | 高 | 両案ともモジュール追加なし。SPO §5.1 の 3 ファイルに限定。波紋（SPO §5.2）の done/delete は変更不要と確認済み |
| テスト工数 | △ | ◎ | 中 | 案A: 当日境界値テストに `mock.patch("todo.cli.datetime")` のセットアップが複雑。`datetime.date.fromisoformat()` 等の他の呼び出しへの副作用リスクがあり、モック対象の境界が不明確になりやすい。案B: `_get_today` のモックが明確で境界値テストの実装コストが低い |
| 学習・調査コスト | ◎ | ○ | 中 | 案A: Python 組み込みパターンのみで学習コスト不要。案B: `_get_today` ヘルパーパターンの習得コストは軽微だが、理由を理解しないと過設計に見える可能性あり |
| 運用・保守コスト（長期） | △ | ○ | 中 | 案A: update コマンド追加時にバリデーション重複実装のリスク（CRS §6 気づき#1: 次回CR候補）。案B: `_validate_due_date()` 再利用により重複を回避できる |

### D：納期

| 評価観点 | 案A | 案B | 重み | 根拠 |
|----------|-----|-----|------|------|
| スケジュール適合性 | ◎ | ◎ | 高 | 両案ともコード変更規模が小さく（3ファイル）スケジュールリスクは低い |
| 技術的リスク | △ | ◎ | 高 | 案A: 当日境界値テストの境界条件（SP-003-001.003）が `mock.patch("todo.cli.datetime")` 形式によるテストになり、テスト実装工程での手戻りリスク（SPO §5.6「必須制約」）。案B: `_get_today` モック形式が明確なためテスト実装工程での手戻りを抑制 |
| 段階的リリース可否 | ○ | ○ | 低 | 両案ともファイル単位の変更が独立しており、models.py → storage.py → cli.py の順に実装可能（SPO §9 気づき#2 の実装順序推奨に沿う） |

---

## 4. 採用方式と理由

**採用方式：** 案B（today 取得関数分離 + save() フィルタ方式）

**採用理由：**

QCD の総合評価で案B が案A を上回る。決定的な差は「テスト容易性」と「技術的リスク」の2観点。

1. **テスト容易性（Q・高重み）**: SPO §5.6 は `datetime.date.today()` のテスト可能性を「必須制約」として明記している。案A のインライン実装では `mock.patch("todo.cli.datetime")` で datetime モジュール全体をモックする必要があり、`datetime.date.fromisoformat()` 等の他の呼び出しへの副作用管理が煩雑になる。案B の `_get_today()` ヘルパーは `mock.patch("todo.cli._get_today")` 一箇所で当日日付を制御でき、SP-003-001.003（当日は期限内）の境界値テストを明確に実装できる。SP-006-001.002 の「today の取得処理を差し替え可能な形で実装することを推奨」にも直接対応する。

2. **技術的リスク（D・高重み）**: 案A はテスト設計工程（TSP）で境界値テストの実装方法を再検討する手戻りリスクがある。SPO §5.6 がこのリスクを「設計工程で DSN・CHD に明記しなければ TSP 工程で手戻りが生じる」と明示している。案B はこのリスクを設計段階で排除する。

3. **拡張性（Q・中重み）**: `_validate_due_date()` の分離により、CRS §6 気づき#1 で次回CR候補として記録されている `update` コマンドの追加時にバリデーションロジックを再利用できる。現時点では YAGNI の観点から過設計とも見えるが、「次回CR候補」として明示的に記録されている拡張に備える妥当性はある。

4. **コスト差の軽微さ**: 案B の追加コードは +15〜20 行（`_get_today` と `_validate_due_date` の2関数）であり、実装工数への影響は軽微。影響ファイル数は両案同一（3件）。

**懸念事項と対策：**

| 懸念事項 | 対策 |
|----------|------|
| `_get_today()` が 1 行の thin wrapper に見えて過設計と感じる可能性がある | CHD に「SP-006-001.002 および SPO §5.6 必須制約への対応」として明記し、設計意図を記録する |
| `_validate_due_date()` は add コマンドからのみ呼ばれる（YAGNI 懸念） | CRS §6 気づき#1（update コマンド次回CR候補）を CHD 気づきメモに記録し、設計意図として明示する |
| `vars(t)` の None 値除外フィルタが save() に追加されることで done・delete コマンドの出力が変わる | SPO §5.2 の確認事項通り動作上の問題はないと判断するが、CHD のテスト設計で done/delete コマンド後の JSON 出力を確認するテストケースを1件追加すること（§5.2 項目8「追加必須テストケース」参照） |
| バリデーション段階 (1)(2) が同一エラーメッセージのため、段階 (2) のカレンダー検証が段階 (1) のパターン検証に隠れることがある | CRS §1 SP-001-001.002 備考「設計方針」通りの仕様。テストケースで (1)(2)(3) 各段階を独立して検証すること |

---

## 5. 変更設計書作成への指針

### 5.1 変更対象識別子の現行シグネチャ

funcmap（SPO-CR-001-funcmap.md §1）から得た現行シグネチャ:

| 識別子 | ファイルパス | 現行シグネチャ | 影響種別 | 備考 |
|--------|------------|--------------|----------|------|
| `add` | `todo/cli.py:13` | `def add(title: str) -> None` | 変更必要 | `--due-date` オプション追加。変更後シグネチャ: `def add(title: str, due_date: Optional[str]) -> None`（Click デコレータ `@click.option("--due-date", default=None, ...)` でデフォルト値管理のため Python 関数引数にデフォルト値なし） |
| `list_tasks` | `todo/cli.py:23` | `def list_tasks() -> None` | 変更必要 | 期限日表示・OVERDUE 判定追加。SP-006-001.002（`_get_today()` 経由の日付単位比較）を適用 |
| `Task` | `todo/models.py:5` | `@dataclass class Task(id: int, title: str, done: bool=False)` | 変更必要 | `due_date: Optional[str] = None` 追加 |
| `save` | `todo/storage.py:22` | `save(tasks: list[Task]) -> None` | 変更必要 | None 値除外フィルタ追加。シグネチャ変更なし |
| `load` | `todo/storage.py:14` | `load() -> list[Task]` | 変更不要（Task 変更前提） | Task(**item) によるアンパック。models.py 変更後に自動適用 |
| `overdue` | （新規作成予定） | （未実装） | 変更必要（新規） | cli.py に @cli.command() として追加 |

### 5.2 CHD で定義すべき内容の方向性

CHD（変更設計書）では以下の事項を定義すること:

**1. 実装順序の制約（SPO §5.6・§9 気づき#2）**
   - models.py → storage.py → cli.py の順で実装すること。`Task(**item)` による辞書アンパックは Task dataclass の `due_date=None` デフォルトが設定された後にのみ安全に動作する。具体的には、既存 JSON に `due_date` キーが含まれている状態（前回の実行で due_date 付きタスクが保存済み）で models.py 変更前に `load()` を実行すると、`Task(**item)` のアンパック時に Task dataclass が `due_date` フィールドを持っていないため TypeError が発生する。models.py を先行変更することでこの TypeError を回避できる

**2. `_get_today()` ヘルパーの設計意図の明記（SP-006-001.002・SPO §5.6 必須制約）**
   - CHD に「`datetime.date.today()` を直接呼び出さず `_get_today()` 経由とすること（SP-006-001.002 に基づくテスト可能性確保）」を明記すること
   - 境界値テスト（当日判定: `due_date == today` が期限内であること）は `mock.patch("todo.cli._get_today")` で実現する

**3. `_validate_due_date()` ヘルパーの3段階バリデーション仕様**
   - 段階 (1): `re.fullmatch(r"\d{4}-\d{2}-\d{2}", due_date)` によるパターンマッチ検証
   - 段階 (2): `parsed = datetime.date.fromisoformat(due_date)` として変数に代入しつつ ValueError キャッチでカレンダー存在検証。変数 `parsed` に代入することで段階 (3) での再利用を可能にし、`fromisoformat` の二重呼び出しを避けること（案Bの設計方針に従う）
   - 段階 (3): `parsed < _get_today()` による過去日付拒否
   - エラーメッセージ: 段階 (1)(2) は「期限日は YYYY-MM-DD 形式で入力してください（例: 2026-06-15）」、段階 (3) は「期限日には本日以降の日付を入力してください（例: 2026-06-15）」。例示日付は固定文字列（SP-001-001.002 備考）
   - `click.ClickException` を raise すること（ルールブック「CLIエラーは click.ClickException を raise」準拠）

**4. save() の None 値除外フィルタ（SP-001-002.001・SPO §5.6）**
   - `{k: v for k, v in vars(t).items() if v is not None}` によるフィルタロジックを save() 内に実装すること
   - `vars(t)` 方式を採用する理由: 現行 `save()` が既に `vars(t)` を使用しており、既存コードスタイルとの一貫性を優先した。`dataclasses.asdict()` はネストされた dataclass がない限り動作は同等だが、将来のフィールド追加時に再評価すること
   - フィルタ適用後の辞書リストを `json.dump()` に渡すこと
   - `done=False` は falsy だが None ではないため除外対象にならないことを確認すること（`if v is not None` であり `if v` ではない点に注意）

**5. list_tasks() の表示ロジック（SP-002-001.001・SP-002-001.002・SP-003-001.001〜003）**
   - 判定フロー: 「期限日あり AND done=False AND due_date < today」→ OVERDUE 表示、「期限日あり AND done=True（完了済み）」→ 期限日あり通常表示（`[x] <id>: <title> (due: YYYY-MM-DD)`）、「期限日あり AND done=False AND due_date >= today」→ 期限日あり通常表示、「期限日なし」→ 既存フォーマット維持。完了済みタスクは done=True のため OVERDUE 判定条件（done=False 必須）に該当せず、期限日ありなら `(due: YYYY-MM-DD)` を付与して表示する（CRS SP-002-001.001 After 準拠）
   - OVERDUE フォーマット: `[OVERDUE] [{status}] {t.id}: {t.title} (due: {t.due_date})`
   - 期限日あり通常フォーマット: `[{status}] {t.id}: {t.title} (due: {t.due_date})`
   - 期限日なしフォーマット: `[{status}] {t.id}: {t.title}`（既存フォーマット維持）

**6. overdue コマンドの定義（SP-004-001.001〜003・SP-004-002.001）**
   - `@cli.command()` デコレータで cli.py に追加
   - 絞り込み条件: `due_date < today` かつ `done=False`（due_date が None のタスクは除外）
   - 0件時: `「期限切れのタスクはありません。」` を標準出力に出力
   - 表示フォーマットは list_tasks の OVERDUE 表示と同一（SP-004-001.003・SP-003-001.001 参照）
   - overdue コマンドの絞り込み条件（done=False 必須）により出力行は常に `[ ]` 状態となる。`status` 変数は list_tasks との実装統一性のために維持する

**7. 後方互換性（SP-005-001.001・ADR-001）**
   - `due_date=None` デフォルト値を Task dataclass に設定することで既存 JSON（due_date フィールドなし）の読み込みが TypeError なく動作することを確認すること
   - 既存 JSON ファイルへの書き込み・変換は行わない

**8. テスト設計工程（TSP）への指示**
   - 追加必須テストケース:
     - `--due-date` 省略時のタスク追加（due_date なしで正常追加されること）
     - `--due-date` 指定時のタスク追加（JSON に due_date フィールドが含まれること）
     - バリデーション段階 (1)(2)(3) それぞれの失敗ケースとエラーメッセージ確認。段階 (3) の失敗ケースは `mock.patch("todo.cli._get_today")` を用いて固定日付で検証すること（実行日依存のテストにしないための必須条件）
     - 当日境界値テスト: `due_date == today` のタスクが list で OVERDUE にならないこと（`mock.patch("todo.cli._get_today")` を使用）
     - 翌日以降の期限日を持つタスクが list で OVERDUE にならないこと
     - 前日以前の期限日を持つタスクが list で OVERDUE になること
     - overdue コマンドで 0件時に正しいメッセージが出力されること
     - overdue コマンドで期限切れタスクが正しくフィルタリングされること
     - 既存 JSON（due_date フィールドなし）の読み込みが正常動作すること（フォールバックテスト）
     - `done=False` タスク保存時に JSON に `"done": false` が出力されること（falsy 値が `if v is not None` フィルタで除外されないことの確認）
     - `title` が空文字列のタスクを保存した場合に `"title": ""` が出力されること（`if v is not None` が `if v` でないことの保証。空文字列は falsy だが None ではない）
     - done コマンド実行後の JSON に `due_date` フィールドが適切に存在すること（due_date 付きタスクを done にした後、save() の None フィルタが due_date を除外しないことの確認）

---

## 6. 気づき・提案メモ

| # | 種別 | 内容 | 対応方針 |
|---|------|------|----------|
| 1 | 改善案 | `_validate_due_date()` 内の段階 (3) 過去日付検証では `_get_today()` を使っているため、バリデーション自体も当日境界値テストで `_get_today` モックが有効。CHD・TSP で明示的に活用すること | CHD・TSP 工程で対応 |
| 2 | 懸念 | `save()` のフィルタロジック `if v is not None` は `done=False` を正しく保持するが、将来 Task フィールドに `0` や空文字列を持つ値が追加された場合も None 以外として保持される。意図通りの動作だが、`if v is not None` の条件が明示的なため保守時の誤解リスクは低い | 保留（現行仕様の範囲内） |
| 3 | 改善案 | 期限日の更新（`todo update <id> --due-date YYYY-MM-DD`）と期限日クリア機能は本CR外。CRS §6 気づき#1 で次回CR候補として記録済み。`_validate_due_date()` ヘルパーはその際に再利用可能 | 次回CR |
| 4 | 情報 | 期限切れ判定の `due_date < today` は Python 文字列比較（ISO 8601 の辞書順で正しく機能する）でも動作するが、型安全のため `datetime.date.fromisoformat(t.due_date) < today` の datetime.date 型比較を推奨する。案Bの設計方針はこれに準拠 | CHD 工程で確認 |

---

## 7. 変更履歴

| 版数 | 日付 | 変更者 | 変更内容 |
|------|------|--------|----------|
| 1.0 | 2026-06-13 | AI（xddp-architect-agent） | 初版作成 |
| 1.1 | 2026-06-13 | AI（xddp-architect-agent） | レビュー指摘 #1〜#9 対応（REV-CR-001-05 v1.0） |
| 1.2 | 2026-06-14 | AI（xddp-architect-agent） | §5.1 の list_tasks エントリに SP-006-001.002 を追記。§5.1 の add() 変更後シグネチャを備考欄に明記。§4 の done/delete テスト記述を §5.2 項目8と一致させて「必須」に変更 |
| 1.3 | 2026-06-14 | 人 | §6 気づきメモ #4 の「案Bの実装イメージ」参照を「案Bの設計方針」に更新。§5.2 項目3 の「案Bの実装イメージに従う」を「案Bの設計方針に従う」に更新（approach-A.md・approach-B.md の実装イメージセクション削除に伴う整合） |
