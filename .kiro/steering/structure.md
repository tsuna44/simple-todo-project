# Project Structure

## Organization Philosophy

アプリケーションは `todo-cli/` サブディレクトリに格納。プロジェクトルートは要求書（`REQ-CR-*.md`）などの開発プロセス文書の置き場。

## Directory Patterns

### アプリケーション本体
**Location**: `todo-cli/todo/`  
**Purpose**: CLI ツールの実装コード（レイヤー別ファイル分割）  
**Example**: `cli.py`（コマンド）、`models.py`（データ）、`storage.py`（永続化）

### テスト
**Location**: `todo-cli/tests/`  
**Purpose**: CLI コマンドの統合テスト（`test_*.py` 形式）  
**Example**: `test_cli.py` で全コマンドをカバー

### プロジェクト要求書
**Location**: プロジェクトルート  
**Purpose**: XDDP の変更要求書（`REQ-CR-*.md`）を配置  
**Example**: `REQ-CR-001_期限管理機能.md`

### 仕様・ステアリング
**Location**: `.kiro/`  
**Purpose**: Kiro Spec-Driven Development の成果物（`specs/`、`steering/`）

## Naming Conventions

- **Pythonファイル**: `snake_case.py`
- **テストファイル**: `test_<対象モジュール>.py`
- **要求書**: `REQ-CR-<番号>_<機能名>.md`

## Code Organization Principles

- 1ファイル1責務: `cli.py` はコマンド定義のみ、ビジネスロジックは持たない
- 新しいコマンドは `cli.py` に Click デコレータで追加し、補助ロジックは `models.py` または `storage.py` に置く
- 新機能のフィールドは `Task` dataclass に追加し、`storage.py` の `load/save` で自動的にシリアライズ

---
_Document patterns, not file trees. New files following patterns shouldn't require updates_
