# Product Overview

シンプルなコマンドラインTODO管理ツール。個人ユーザーがローカル環境でタスクを管理する。

## Core Capabilities

- タスクの追加・一覧表示・完了マーク・削除
- JSON ファイルへのローカル永続化（`~/.todo-cli/tasks.json`）
- `TODO_STORAGE` 環境変数によるストレージパスのオーバーライド（テスト分離に活用）

## Target Use Cases

- 開発者がターミナル上でタスクを素早く記録・管理する
- Agentic SDLC（XDDP + Kiro Spec-Driven Development）の実践・学習用プロジェクト

## Value Proposition

CLI の直感的なサブコマンド体系（`todo add / list / done / delete`）により、最小限の操作でタスク管理ができる。

---
_Focus on patterns and purpose, not exhaustive feature lists_
