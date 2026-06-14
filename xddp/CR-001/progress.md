# 進捗管理

**CR番号：** CR-001  
**タイトル：** {変更タイトル}  
**開始日：** 2026-06-10  
**最終更新：** 2026-06-14

---

## 工程進捗

| # | 工程 | 担当 | 状態 | 詳細ステップ | 成果物 | 完了日 |
|---|------|------|------|------------|--------|--------|
| 1 | 要求書作成 | 人 | ✅ 完了 | - | [REQ-CR-001.md](../REQ-CR-001.md) | 2026-06-10 |
| 2 | 要求分析・整理 | AI | ✅ 完了 | - | [ANA-CR-001.md](02_analysis/ANA-CR-001.md) | 2026-06-10 |
| 3 | 変更要求仕様書作成 | AI | 👀 レビュー待ち | Step B2: 人レビュー待ち | - | 2026-06-12 |
| 4 | スペックアウト | AI | ✅ 完了 | - | [SPO-CR-001.md](04_specout/todo-cli/SPO-CR-001.md) | 2026-06-13 |
| 5 | 変更要求仕様書更新・TM作成 | AI | ✅ 完了 | - | [CRS-CR-001.md](03_change-requirements/CRS-CR-001.md) | 2026-06-13 |
| 6 | 実装方式検討 | AI | 👀 レビュー待ち | Step B2: 人レビュー待ち | [DSN-CR-001.md](05_architecture/todo-cli/DSN-CR-001.md) | 2026-06-13 |
| 7 | 変更設計書作成 | AI | ✅ 完了 | - | [CHD-CR-001.md](06_design/todo-cli/CHD-CR-001.md) | 2026-06-13 |
| 8 | 変更要求仕様書フィードバック | AI | ✅ 完了 | - | （設計フィードバックなし） | 2026-06-13 |
| 9 | コーディング | AI | ✅ 完了 | - | [CODING-CR-001-todo-cli.md](07_coding/CODING-CR-001-todo-cli.md) | 2026-06-14 |
| 10 | 静的検証 | AI | ✅ 完了 | - | [VERIFY-CR-001-todo-cli.md](08_code-review/VERIFY-CR-001-todo-cli.md) | 2026-06-14 |
| 11 | テスト設計 | AI | ✅ 完了 | - | [TSP-CR-001.md](09_test-spec/todo-cli/TSP-CR-001.md) | 2026-06-14 |
| 12 | テスト実行 | AI／人 | ✅ 完了 | - | [TRS-CR-001-01.md](10_test-results/todo-cli/TRS-CR-001-01.md) | 2026-06-14 |
| 13 | 不具合修正 | AI | ✅ 完了 | N/A（NG なし） | - | 2026-06-14 |
| 14 | 不具合フィードバック | AI | ✅ 完了 | N/A（NG なし） | - | 2026-06-14 |
| 15 | 最新仕様書作成 | AI | ✅ 完了 | - | latest-specs/ 以下（下記参照） | 2026-06-14 |

### 状態凡例

| 記号 | 状態 |
|------|------|
| ⬜ | 未着手 |
| 🔄 | 進行中 |
| 👀 | レビュー待ち |
| 🔁 | 差し戻し・修正中 |
| ✅ | 完了 |
| ⏭️ | スキップ（対象外） |

---

## 工程15 更新仕様書ファイル一覧

<!-- xddp.09.specs が自動記録。xddp.close Step C0-3 で保護対象判定に使用する。-->
<!-- 工程15を実施しない場合は空のままにする。 -->

### ユースケース（新規生成 v1.0.0）

- `xddp/latest-specs/system/use-cases/set-task-due-date/description.md`
- `xddp/latest-specs/system/use-cases/view-task-due-dates/description.md`
- `xddp/latest-specs/system/use-cases/identify-overdue-tasks/description.md`
- `xddp/latest-specs/system/use-cases/list-overdue-tasks/description.md`
- `xddp/latest-specs/system/use-cases/ensure-data-backward-compatibility/description.md`
- `xddp/latest-specs/system/use-cases/date-unit-task-management/description.md`

### Overview（新規生成 v1.0.0）

- `xddp/latest-specs/todo-cli/overview/architecture.md`
- `xddp/latest-specs/todo-cli/overview/dfd.md`

### モジュール仕様（新規生成 v1.0.0）

- `xddp/latest-specs/todo-cli/todo/spec.md`
- `xddp/latest-specs/todo-cli/todo/structure.md`
- `xddp/latest-specs/todo-cli/todo/state-machine.md`
- `xddp/latest-specs/todo-cli/todo/sequences/main-seq.md`

---

## 備考・メモ

{特記事項・ブロッカー・判断事項等}
⚠️ 工程3: 未解決指摘あり（xddp/CR-001/03_change-requirements/review/03_change-requirements-review.md）

---

## 気づき・提案メモ

> 各工程で気づいた修正すべき内容・改善案・懸念事項を自由に記録する。  
> 現在のCRスコープ外の内容も記載可。次のCR起票・バックログの入力として活用する。

| # | 種別 | 内容 | 対応方針 |
|---|------|------|----------|
| 1 | 修正点／改善案／懸念／質問 | {内容} | 今回対応／次回CR／保留／却下 |

---

## CR クローズ

- **クローズ日：** 2026-06-14
- **改善バックログ追加：** 6件（要確認: 0件）
- **知見ログ追加：** 6件（要確認LL: 0件）
- **ステータス：** ✅ 完了・クローズ済み
