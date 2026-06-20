# Requirements Document

## Introduction
todo-cli 利用者がタスクの優先順位を判断しやすくするため、期限日の設定・表示・期限切れ識別・期限切れ一覧コマンドを提供する。

## Boundary Context (Optional)
- **In scope**: タスク作成時の期限日入力（当日以降のみ）、一覧表示での期限日表示、期限切れ状態の識別、期限切れタスク専用コマンド、期限未設定タスクの継続利用
- **Out of scope**: 時刻・タイムゾーン管理、通知/リマインダー、カレンダー連携、自動優先度算出、期限順ソート
- **Adjacent expectations**: 既存の `done`/`delete` 利用体験を維持し、既存データの期限未設定タスクも一覧表示できること

## Requirements

### Requirement 1: 期限日の設定
**Objective:** As a todo-cli 利用者, I want タスク作成時に期限日を指定できる, so that 取り組み期限を明確にできる

#### Acceptance Criteria
1. When 利用者が `todo add` に有効な `YYYY-MM-DD` 形式の期限日を指定したとき, the todo CLI shall 期限日を保存してタスクを作成する
2. If 利用者が無効な日付形式または存在しない日付を指定したとき, then the todo CLI shall タスクを作成せず入力エラーを表示する
3. If 利用者が過去の日付を期限日として指定したとき, then the todo CLI shall タスクを作成せずエラーを表示する
4. The todo CLI shall 期限日を指定しないタスク作成も受け付ける

### Requirement 2: 期限日の表示
**Objective:** As a todo-cli 利用者, I want 一覧で各タスクの期限情報を確認できる, so that 優先順位を判断できる

#### Acceptance Criteria
1. When 利用者が `todo list` を実行したとき and タスクに期限日が設定されている場合, the todo CLI shall 各タスク行に期限日を `due: YYYY-MM-DD` 形式で表示する
2. While タスクに期限日が設定されていない場合, the todo CLI shall 期限情報なしでそのタスクを一覧表示する
3. The todo CLI shall 期限切れ状態・完了状態・期限日を同一タスク行に表示する

### Requirement 3: 期限切れタスクの識別
**Objective:** As a todo-cli 利用者, I want 期限切れタスクを明確に識別できる, so that 対応優先度を上げられる

#### Acceptance Criteria
1. When 利用者が `todo list` を実行したとき and 未完了タスクの期限日が当日より前の場合, the todo CLI shall そのタスクに期限切れマーカーを表示する
2. If 未完了タスクの期限日が当日の場合, then the todo CLI shall 期限切れとして扱わない
3. While タスクが完了状態の場合, the todo CLI shall 期限日が過去であっても期限切れマーカーを表示しない

### Requirement 4: 期限切れタスク一覧コマンド
**Objective:** As a todo-cli 利用者, I want 期限切れタスクだけを素早く確認できる, so that 優先対応が必要なタスクに集中できる

#### Acceptance Criteria
1. When 利用者が `todo overdue` を実行したとき, the todo CLI shall 未完了かつ期限日が当日より前のタスクのみを一覧表示する
2. When 利用者が `todo overdue` を実行したとき and 期限切れタスクが存在しない場合, the todo CLI shall その旨のメッセージを表示する

### Requirement 5: 既存データとの整合性
**Objective:** As an 運用者, I want 既存タスクデータを壊さずに期限管理機能を利用できる, so that 既存運用を中断せずに機能追加できる

#### Acceptance Criteria
1. When 期限情報を持たない既存タスクを読み込んだとき, the todo CLI shall エラーなくタスク一覧を表示する
2. When 期限日を設定したタスクを保存後に `todo list` を実行したとき, the todo CLI shall 設定した期限日と同じ値を表示する
