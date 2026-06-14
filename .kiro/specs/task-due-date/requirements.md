# Requirements Document

## Introduction
todo-cli（ターミナルベースの TODO 管理ツール）を使うユーザーが、タスクに期限日を設定・確認・管理できるようにする。現在は期限の概念がなくタスクの優先度管理が困難なため、期限日フィールドの追加と期限切れタスクの識別・絞り込み機能を追加する。

## Boundary Context
- **In scope**: 期限日（YYYY-MM-DD）の設定・表示・期限切れ判定・`overdue` サブコマンドによる絞り込み
- **Out of scope**: 期限日によるソート、期限前の通知・リマインダー、繰り返しタスク（recurring tasks）
- **Adjacent expectations**: 既存の `~/.todo-cli/tasks.json` に期限日を持たないタスクが保存されている場合でも、todo-cli は正常に動作する

## Requirements

### Requirement 1: 期限日の設定
**Objective:** タスクを管理するユーザーとして、タスク追加時にオプションで期限日を指定したい。期限を意識してタスクを管理できるようにするため。

#### Acceptance Criteria
1. When ユーザーが期限日オプション付きで `todo add` を実行したとき, the todo-cli shall タスクを YYYY-MM-DD 形式の期限日付きで保存する
2. When ユーザーが期限日オプションなしで `todo add` を実行したとき, the todo-cli shall タスクを期限日なしで保存し、既存の動作を維持する
3. If 期限日オプションに YYYY-MM-DD 形式以外の値が指定されたとき, then the todo-cli shall エラーメッセージを表示してタスクを保存しない

### Requirement 2: 期限日の表示
**Objective:** タスクを管理するユーザーとして、一覧に期限日を表示したい。タスクの期限が一目で分かるようにするため。

#### Acceptance Criteria
1. When ユーザーが `todo list` を実行したとき, the todo-cli shall 期限日を持つタスクに対して YYYY-MM-DD 形式の期限日を表示する
2. When ユーザーが `todo list` を実行したとき, the todo-cli shall 期限日を持たないタスクに対して現行の表示形式を維持する（期限日欄なし）

### Requirement 3: 期限切れタスクの強調表示
**Objective:** タスクを管理するユーザーとして、期限切れのタスクを一覧で識別したい。対応が遅れているタスクを見逃さないようにするため。

#### Acceptance Criteria
1. When ユーザーが `todo list` を実行したとき, the todo-cli shall 期限日が本日より前かつ未完了のタスクに `[OVERDUE]` マーカーを表示する
2. While タスクが完了済みのとき, the todo-cli shall 期限日が本日より前であっても `[OVERDUE]` マーカーを表示しない
3. While タスクの期限日が本日と同日のとき, the todo-cli shall `[OVERDUE]` マーカーを表示しない（本日は猶予あり）

### Requirement 4: 期限切れタスクの絞り込み表示
**Objective:** タスクを管理するユーザーとして、期限切れタスクのみを一覧表示したい。優先対応が必要なタスクに集中できるようにするため。

#### Acceptance Criteria
1. When ユーザーが `todo overdue` を実行したとき, the todo-cli shall 期限日が本日より前かつ未完了のタスクのみを表示する
2. When ユーザーが `todo overdue` を実行したとき and 期限切れタスクが存在しないとき, the todo-cli shall "No overdue tasks." を表示する

### Requirement 5: 後方互換性
**Objective:** 既存ユーザーとして、現在保存されているタスクデータが引き続き正常に動作したい。移行コストなく新機能を利用できるようにするため。

#### Acceptance Criteria
1. The todo-cli shall 期限日を持たない既存タスクデータを読み込んだとき、エラーを発生させずに正常に動作する
2. The todo-cli shall 期限日を持たない既存タスクを `todo list` で表示したとき、従来と変わらない形式で表示する
