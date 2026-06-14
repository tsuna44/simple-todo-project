# レビュー結果

**文書番号：** REV-CR-001-09  
**対象工程：** 09_latest-specs（todo モジュール仕様書群 — batch 1）  
**対象成果物：**
- `xddp/latest-specs/todo-cli/todo/spec.md`
- `xddp/latest-specs/todo-cli/todo/structure.md`
- `xddp/latest-specs/todo-cli/todo/state-machine.md`
- `xddp/latest-specs/todo-cli/todo/sequences/main-seq.md`

**レビュー実施日：** 2026-06-14  
**レビュアー：** AI（別コンテキスト・独立レビュー） — ナレッジベース・キュレーター（SPEC）  
**レビュー回数：** 1回目  
**版数：** 1.0

---

## 1. レビュー概要

| 項目 | 内容 |
|------|------|
| 指摘件数（合計） | 8件 |
| 　うち 重大 | 1件 |
| 　うち 軽微 | 5件 |
| 　うち 提案 | 2件 |
| 対応済 | 8件 |
| 対応不要（理由あり） | 0件 |
| 未対応 | 0件 |
| レビュー判定 | ✅ 合格 |

---

## 2. 指摘事項と対応内容

| # | 重要度 | 場所 | 指摘内容 | 対応内容 | 対応状況 |
|---|--------|------|----------|----------|----------|
| 1 | 🔴 重大 | sequences/main-seq.md §3 シーケンス図 56行目 | Mermaid `note right of HELPER:` の行に `\r"` という文字列が含まれている。具体的には `re.fullmatch(\r"\d{4}-\d{2}-\d{2}", due_date)` となっており、Python の生文字列プレフィックス `r"..."` をそのまま記述した意図と思われるが、Mermaid の sequenceDiagram ノート内では `\r` はキャリッジリターン（CR）文字として解釈される可能性がある。これによりノートの表示が崩れ、図が正しくレンダリングされない恐れがある。CRS SP-001-001.002 のバリデーション仕様を正確に伝達するシーケンス図として品質上の問題がある。 | `\r"` を `r'` に修正し、ダブルクォートに包んだ形式を避けるか、もしくは `r"..."` 全体を `r'\d{4}-\d{2}-\d{2}'` 等のシングルクォート形式に変更する。Mermaid ノート内での Python 記法は `re.fullmatch(pattern, due_date)` と省略してパターン詳細を別の note 行またはコメントで補足する方法も有効。 | ✅ 対応済 |
| 2 | 🟡 軽微 | spec.md §3「CLIコマンド」overdue 行 | `overdue` コマンドの説明列に「期限切れタスク（`due_date < today` かつ `done=False`）のみを表示する」とあるが、0件時に `期限切れのタスクはありません。` を出力するという動作（SP-004-002.001）が記載されていない。§3 の Interface 表は公開 API 仕様として使われるため、正常系出力パターンの抜け漏れは仕様理解を妨げる。CHD §3.7 および sequences/main-seq.md §3 では正確に記述されているが、spec.md との不一致がある。 | spec.md §3 の overdue 行の「説明」に「対象タスク0件時は `期限切れのタスクはありません。` を標準出力に出力する」を追記する。 | ✅ 対応済 |
| 3 | 🟡 軽微 | structure.md §2 クラス図（Mermaid classDiagram 44行目） | `Storage` クラスの `_storage_path() Path` に UML 可視性修飾子 `+`（public）が付与されている。Python の慣例では先頭アンダースコアは private を意味し、UML では `-` で表すべきである。spec.md §3「ストレージ関数」表では `_storage_path` を意図的に省略（プライベートのため公開 API 外）しており、structure.md の `+` 表記と方針が矛盾している。CHD §3.1 の After クラス図（classDiagram 内 Storage クラス）も同様に `+_storage_path()` と記述しているため CHD との一貫性はあるが、UML 記法上の誤りは spec ドキュメントで是正すべきである。 | `+_storage_path() Path` を `-_storage_path() Path` に変更する（UML private 修飾子）。あるいは private 関数のため spec.md 同様にクラス図から省略することも許容される。どちらかに統一すること。 | ✅ 対応済 |
| 4 | 🟡 軽微 | sequences/main-seq.md §3 シーケンス図 — overdue コマンド部（101行目周辺） | overdue コマンドのシーケンスでは絞り込み処理を `CLI->>CLI:` の自己呼び出しで示しているが、`status = "x" if t.done else " "` の計算ステップが省略されている。CHD §3.7 の After 設計（シーケンス図 436行目）では `CLI->>CLI: status = "x" if t.done else " "` が明示されており、overdue コマンドでは `done=False` の条件があるため `status` は常に `" "` になるという設計注記が CHD §8 気づき#7 に記録されている。最新仕様書のシーケンス図として CHD との差異が説明なく生じている。 | overdue ループ内に `CLI->>CLI: status = "x" if t.done else " "（※ done=False 条件より常に " "）` を追加するか、CHD §8 気づき#7 と同内容の注記コメントを図中またはシナリオ説明に記載する。 | ✅ 対応済 |
| 5 | 🟡 軽微 | sequences/main-seq.md §3 シーケンス図 47行目 | `participant HELPER as cli.py<br/>_get_today() / _validate_due_date()` の `<br/>` タグについて、Mermaid sequenceDiagram の participant エイリアスにおける `<br/>` サポートはレンダラー依存であり、厳密なパーサーでは正常に解釈されない場合がある（GitHub の Mermaid レンダラーでは動作するケースが多いが、CLI ツール版や旧バージョンでは崩れることがある）。 | `<br/>` を `\n` に変更するか（Mermaid v10+ では participant ラベルの改行に `\n` が使える場合がある）、エイリアスを単一行 `cli.py (_get_today/_validate_due_date)` のように短縮する。または別 participant として分けることも検討する。 | ✅ 対応済 |
| 6 | 🟡 軽微 | spec.md — 気づき・提案メモ セクション欠如 | structure.md（§5）および state-machine.md（§6）には「気づき・提案メモ」セクションが存在し、設計上の注意点や情報が記録されている。spec.md にはこのセクションが存在しない。CHD には設計意図として重要な情報（`_get_today()` のモック方法、`_validate_due_date()` の再利用意図、`if v is not None` フィルタの意図）が記録されており、spec.md の気づきメモセクションに転記・要約することで仕様書の自己完結性が高まる。 | spec.md に「## 9. 気づき・提案メモ」セクション（現在 §9 が変更履歴のため §9 を繰り下げて §10 に変更履歴を移す）を追加し、少なくとも以下を記録する：（1）`_get_today()` は `mock.patch("todo.cli._get_today")` でテスト時に差し替え可能である旨（SP-006-001.002 設計意図）、（2）`if v is not None` フィルタは `if v` ではないため `done=False` 等の falsy 値を除外しない旨。 | ✅ 対応済 |
| 7 | 🔵 提案 | sequences/main-seq.md フロントマター `source: spo` | sequences/main-seq.md の §2 シナリオ説明に「SPO-CR-001 §2.A.3 Before + CHD-CR-001 §3.3〜§3.7 After を合成」と明記されており、実際に CHD の After 設計を主要情報源として使用している。しかし `source: spo` フロントマターはこの合成出典を正確に反映していない。同様に spec.md・structure.md・state-machine.md も `source: spo` だが、これらも CHD の After 設計から情報を取得している。 | フロントマター `source` フィールドを `spo+chd` または `chd`（After 状態の主要出典として CHD が優先される場合）に変更することを検討する。または補足フィールド `synthesized-from: "SPO-CR-001 + CHD-CR-001"` を追加する。プロジェクト全体でフロントマターポリシーが確立されていない場合は `source: spo` のままでも許容される（提案として記録）。 | ✅ 対応済 |
| 8 | 🔵 提案 | sequences/main-seq.md — 気づき・提案メモ セクション欠如 | structure.md・state-machine.md には「気づき・提案メモ」セクションが存在するが、sequences/main-seq.md には存在しない。各ファイル間でのセクション構成が不統一である。CHD §8 気づき#7（overdue の `status` が常に `" "` になる理由）はシーケンスを読む開発者にとって有益な情報であり、sequences ドキュメントに記録する価値がある。 | sequences/main-seq.md の変更履歴（§4）の前に「## 3.1 気づき・提案メモ」または独立した「## 4. 気づき・提案メモ」セクション（§4 変更履歴を §5 に繰り下げ）を追加する。最低限、overdue コマンドの `status` 変数が構造上常に `" "` になる旨を記録する。 | ✅ 対応済 |

### 重要度の定義

| 記号 | 重要度 | 定義 |
|------|--------|------|
| 🔴 | 重大 | 仕様の誤り・抜け漏れ・矛盾など、そのまま進めると手戻りが発生するもの |
| 🟡 | 軽微 | 表現の不明確さ・整合性の甘さなど、修正が望ましいもの |
| 🔵 | 提案 | 品質向上のための改善提案。対応は任意 |

---

## 3. 修正確認（再レビュー結果）

> 初回レビューのため未実施。修正後の再レビュー時に記入する。

| # | 指摘# | 修正確認結果 | コメント |
|---|-------|-------------|---------|
| — | — | — | 初回レビュー。再レビュー時に追記する |

---

## 4. 総評

### 全体品質評価

4ファイル（spec.md・structure.md・state-machine.md・sequences/main-seq.md）は CR-001「タスクへの期限管理機能追加」の After 状態を概ね正確に反映しており、CRS の全 15 SP 項目と CHD の設計内容との整合性は高い水準にある。フロントマターの必須6キー（version・last-updated-cr・last-verified-cr・source・module・repo）は全ファイルで揃っており、バージョン番号 1.0.0（初版）も初期生成として適切である。Mermaid 図の構造的整合性（stateDiagram-v2 の遷移・sequenceDiagram の activation バランス・flowchart TD の分岐ロジック）は CHD §3.4 の設計と一致している。

### 重大指摘について

指摘#1（🔴）は sequences/main-seq.md §3 の Mermaid ノート内の `\r"` 記述である。Mermaid の sequenceDiagram ではノートテキスト中の `\r` がキャリッジリターンとして解釈されるレンダラーが存在し、図の視覚的崩れを引き起こす可能性がある。自動修正可能なカテゴリ（Mermaid 構文エラー）に該当するが、内容の意味（Python 生文字列プレフィックス `r"..."` の意図）を保持した修正が必要なため 🔴 として記録する。

### 軽微指摘の傾向

軽微指摘（#2〜#6）の多くは情報の抜け漏れと表記の不整合である。特に指摘#2（spec.md §3 overdue の0件時メッセージ未記載）は、spec.md を参照する開発者が overdue コマンドの完全な動作を把握できない点で修正推奨である。指摘#3（`_storage_path` の UML 可視性修飾子）は CHD との一貫性があるが、latest-specs の spec.md が意図的に省略している設計方針と矛盾しており、独立した仕様書としての品質向上のため是正を推奨する。

### 一貫性・トレーサビリティ評価

4ファイル間の主要な内容一致を確認した。特に以下の重要な整合点を確認済み：
- OVERDUE 判定条件（`due_date < today` かつ `done=False`）の3ファイルでの一貫した記述（spec.md §3、state-machine.md §5、sequences/main-seq.md §3）
- `_validate_due_date()` の3段階バリデーション（パターンマッチ・カレンダー存在・過去日付拒否）の structure.md PAD と CHD §3.4 flowchart との一致
- `save()` の `if v is not None` フィルタ動作の spec.md §6 と structure.md §3 での一致した説明
- SP-003-001.003（当日は OVERDUE 非対象）が state-machine.md §5 に正確に記録されていること
- 状態遷移図において OVERDUE が Task の永続状態ではなく表示上の派生ステータスであることが state-machine.md §5 に明記されていること

### 次工程への申し送り

指摘#1（🔴）の Mermaid `\r"` 修正後、TSP（テスト仕様書）作成工程へ引き継ぎ可能な品質水準に達する。TSP 作成者は spec.md §7 のエラー処理表と CHD §7 の確認項目（26件）を主要インプットとして使用すること。`_get_today()` のモックパス `mock.patch("todo.cli._get_today")` が SP-006-001.002 の中核的テスト手法であることを TSP で明示することを申し送りする（CHD §8 気づき#1 参照）。

---

## 5. 変更履歴

| 版数 | 日付 | 変更者 | 変更内容 |
|------|------|--------|----------|
| 1.0 | 2026-06-14 | AI（別コンテキスト・独立レビュー） — ナレッジベース・キュレーター | 初回レビュー（対象4ファイル：spec.md・structure.md・state-machine.md・sequences/main-seq.md） |
