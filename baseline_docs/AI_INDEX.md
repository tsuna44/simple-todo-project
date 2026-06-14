# AI向けナビゲーションインデックス
> 新規開発開始時に clone してこのファイルを AI に注入してください。

<!-- セクション管理: 各スキルが対応セクションを自動 upsert する。手動編集時は見出し名を変えないこと。 -->

## ユースケース一覧
<!-- xddp.09.specs（先行 upsert）と xddp.close Step C2 が更新する -->
| ユースケース | 目的（1行） | description | 関連モジュール | 最終更新CR |
|---|---|---|---|---|
| set-task-due-date | タスクへの期限日設定（`--due-date` オプション・3段階バリデーション付き） | [description.md](system/specs/use-cases/set-task-due-date/description.md) | todo-cli/todo | CR-001 |
| view-task-due-dates | タスク一覧での期限日・OVERDUE プレフィックス表示 | [description.md](system/specs/use-cases/view-task-due-dates/description.md) | todo-cli/todo | CR-001 |
| identify-overdue-tasks | 期限切れタスクの識別（`due_date < today AND done=False`） | [description.md](system/specs/use-cases/identify-overdue-tasks/description.md) | todo-cli/todo | CR-001 |
| list-overdue-tasks | 期限切れタスクのみ絞り込み一覧表示（`todo overdue` コマンド） | [description.md](system/specs/use-cases/list-overdue-tasks/description.md) | todo-cli/todo | CR-001 |
| ensure-data-backward-compatibility | 既存データ（`due_date` キーなし）の後方互換性確保 | [description.md](system/specs/use-cases/ensure-data-backward-compatibility/description.md) | todo-cli/todo | CR-001 |
| date-unit-task-management | 日付単位での期限管理（YYYY-MM-DD 文字列・型安全比較） | [description.md](system/specs/use-cases/date-unit-task-management/description.md) | todo-cli/todo | CR-001 |

## リポジトリ別仕様書
<!-- xddp.close Step C2 が更新する -->
| リポジトリ | バージョン | overview | モジュール数 | 最終更新CR |
|---|---|---|---|---|
| [todo-cli](todo-cli/specs/) | v1.0（最終更新CR: CR-001） | [overview](todo-cli/specs/overview/) | 1 モジュール | CR-001 |

## モジュール別最新仕様
<!-- xddp.09.specs（先行 upsert）と xddp.close Step C2 が更新する -->
| リポジトリ | モジュール | spec | structure | state | 最終更新CR |
|---|---|---|---|---|---|
| todo-cli | todo | [spec.md](todo-cli/specs/todo/spec.md) | [structure.md](todo-cli/specs/todo/structure.md) | [state-machine.md](todo-cli/specs/todo/state-machine.md) | CR-001 |

## クロスインタフェース一覧
<!-- マルチリポジトリ構成（REPOS: が2エントリ以上）の場合のみ使用。xddp.close Step C2 が更新する -->
| インタフェース | spec | schema | バージョン | 最終更新CR |
|---|---|---|---|---|
| （xddp.close 実行後に自動追記） | — | — | — | — |

## リポジトリ別設計書・テスト仕様書
<!-- xddp.close Step C4/C5 が更新する -->
| リポジトリ | 設計書（DSN・CHD） | テスト仕様（TSP） |
|---|---|---|
| todo-cli | [DSN-CR-001-comparison.md](todo-cli/design/DSN-CR-001-comparison.md) / [CHD-CR-001.md](todo-cli/design/CHD-CR-001.md) | [TSP-CR-001.md](todo-cli/test/TSP-CR-001.md) |

## 共通知識
<!-- xddp.close Step C6 が更新する -->
| ドキュメント | 説明 |
|---|---|
| [project-rulebook.md](project-rulebook.md) | プロジェクト共通規約（最終更新CR: CR-001） |
| [todo-cli/project-rulebook.md](todo-cli/project-rulebook.md) | todo-cli 固有規約・ADR・禁止事項（最終更新CR: CR-001） |
| [improvement-backlog.md](improvement-backlog.md) | 改善バックログ（6件、最終更新CR: CR-001） |

## 知識参照ガイド

> `{repo}` は `xddp.config.md` の `REPOS:` エントリ名が入るパターン表記（例: `todo-cli`）。
> 具体的なファイルは上記各テーブルのリンクを参照のこと。

| 知りたいこと | 参照先パターン |
|---|---|
| 現在の機能仕様（What it does） | `baseline_docs/{repo}/specs/{module}/spec.md`（→「モジュール別最新仕様」テーブル） |
| 設計判断の根拠（Why it was designed this way） | `baseline_docs/{repo}/design/DSN-{CR}.md`（→「リポジトリ別設計書」テーブル） |
| 過去の実装パターン・知見 | `xddp/lessons-learned.md`（作業中）/ `baseline_docs/{repo}/knowledge/lessons-learned.md`（クローズ済み）<br>タグ検索例: `#方式検討` `#設計` `#コーディング` `#リスク` `#テスト` `#プロセス` |
| プロジェクト規約・禁止事項 | `xddp/project-rulebook.md` / `xddp/project-rulebook-{repo}.md` |
| テスト仕様 | → 上記「テスト仕様（TSP）」テーブルを参照 |

> このセクションは初回 xddp.close 時に自動生成されます。知識ディレクトリ構造変更後に更新するには、このセクションを削除して xddp.close を再実行してください。
