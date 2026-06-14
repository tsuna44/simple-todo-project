# Technology Stack

## Architecture

レイヤードアーキテクチャ（CLI → Models → Storage）。各層の責務を明確に分離する。

- **CLI層** (`cli.py`): Click コマンド定義のみ。ビジネスロジックを持たない
- **Model層** (`models.py`): データ構造定義（dataclass）
- **Storage層** (`storage.py`): JSON ファイルへの読み書き

## Core Technologies

- **Language**: Python 3.10+
- **CLI Framework**: Click 8.0+
- **Data Model**: `dataclasses.dataclass`
- **Persistence**: JSON（標準ライブラリ）

## Key Libraries

- `click` — CLI コマンド・オプション・引数の定義
- `pytest` + `click.testing.CliRunner` — CLI コマンドの統合テスト
- `pytest-cov` — カバレッジ計測

## Development Standards

### Type Safety
Python の型ヒントを使用。dataclass フィールドに型アノテーションを必ず付ける。

### Testing
- `CliRunner` を使ったコマンドレベルの統合テスト（ユニットテストより CLI の振る舞いを優先）
- `TODO_STORAGE` 環境変数 + `monkeypatch` でストレージを `tmp_path` に差し替えてテスト分離
- モックは使わず、実ファイル I/O でテストする

### Code Quality
シンプルさを優先。過剰な抽象化を避ける。

## Development Environment

### Required Tools
- Python 3.10+
- 仮想環境: `todo-cli/.venv`（プロジェクトローカル）
- パッケージ管理: `setuptools`（`pyproject.toml`）

### Common Commands
```bash
# 仮想環境有効化
source todo-cli/.venv/bin/activate

# 開発インストール
pip install -e "todo-cli[dev]"

# テスト実行
cd todo-cli && pytest

# カバレッジ付きテスト
cd todo-cli && pytest --cov
```

## Key Technical Decisions

- **JSON + dataclasses の直接マッピング**: ORM 不要のシンプルな永続化。`vars(task)` でシリアライズ、`Task(**item)` でデシリアライズ
- **環境変数によるストレージ切り替え**: テスト時に `tmp_path` を使うことでホームディレクトリを汚染しない

---
_Document standards and patterns, not every dependency_
