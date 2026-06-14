# プロジェクト Steering（プロジェクト記憶）

> **更新ルール：**
> - 追加型で更新する（既存エントリを消さず、末尾に追記する）
> - 各エントリに更新日と理由を記載する
> - パターン中心で記述する（個別ファイルの列挙ではなく）
> - 1セクション 100〜200 行を目安に保つ
> - 認証情報・APIキーは絶対に記載しない
> - 未記入セクションは `/xddp.fill-rulebook` を実行することで CR の記述内容をもとに自動ドラフトできます

---

## 1. プロジェクト概要

```
PROJECT_NAME: todo-cli
LANGUAGE: Python 3.10+
FRAMEWORK: Click 8.0（CLIフレームワーク）
ARCHITECTURE: CLIツール（モノリス）
DB: JSONファイル（~/.todo-cli/tasks.json / $TODO_STORAGE 環境変数で上書き可）
TEST_FRAMEWORK: pytest
```

---

## 1.5 リポジトリ構成（REPOS: に複数エントリがある場合のみ記入）

> リポジトリ名は `xddp.config.md` の `REPOS:` のキーと一致させること。
> 詳細なインタフェース仕様・クロスリポジトリ規約は `project-rulebook-cross.md` に記載する。

| リポジトリ名 | 役割 | 主要技術 |
|------------|------|---------|
| （例）tasksaas-api | REST API サーバー | FastAPI, SQLAlchemy |
| （例）tasksaas-worker | バックグラウンドジョブ | Celery, Redis |
| （例）tasksaas-notify | 通知サービス | FastAPI, SMTP |
| （例）tasksaas-shared | 共有モデル・ユーティリティ | Python パッケージ |

---

## 2. 命名規約

### ファイル・ディレクトリ
```
# ソースファイル: snake_case.py（例: cli.py, models.py, storage.py）
# テストファイル: test_*.py（例: test_cli.py）
# ディレクトリ: snake_case/（例: todo/, tests/）
```

### クラス・関数・変数
```
# クラス: PascalCase（例: Task）
# 関数・メソッド: snake_case（例: load, save, list_tasks）
# 定数: UPPER_SNAKE_CASE（例: DEFAULT_STORAGE）
# プライベート関数: _prefix（例: _storage_path）
```

### DB・API
```
# DBなし（JSONファイルストレージ）
# APIエンドポイントなし（CLIツール）
# CLIコマンド名: 短縮小文字（例: add, list, done, delete）
# CLIオプション名: --kebab-case（Click の慣習に従う）
```

---

## 3. アーキテクチャ決定記録（ADR）

> 採用・不採用を問わず、重要な設計判断とその理由を記録する。

<!-- ADRエントリのフォーマット:
### ADR-NNN: （タイトル）
- **決定:** （採用した方式）
- **理由:** （なぜこの方式を選んだか）
- **却下した代替案:** （なぜ却下したか）
- **記録日:** 2026-06-10
-->

> git log からは ADR 候補が見つかりませんでした（Initial commit のみ）。コードベースから推定した設計判断を記録します。

#### ADR-候補-001: JSON ファイルをストレージとして採用
- **状態:** ドラフト（コードベースから推定 — 人による確認・修正が必要）
- **コミット:** ecd90b4 — 2026-06-10
- **推定内容:** SQLite 等の組み込みDBではなく JSON ファイル（`~/.todo-cli/tasks.json`）をデータストアとして採用。CLI ツールとしての軽量性・インストール不要を優先した判断と推定される。

#### ADR-候補-002: Click を CLI フレームワークとして採用
- **状態:** ドラフト（コードベースから推定 — 人による確認・修正が必要）
- **コミット:** ecd90b4 — 2026-06-10
- **推定内容:** Python 標準の `argparse` ではなく `click>=8.0` を採用。デコレータベースのコマンド定義・ヘルプメッセージ自動生成・テスト用 `CliRunner` を活用。

#### ADR-候補-003: `@dataclass` で Task モデルを定義
- **状態:** ドラフト（コードベースから推定 — 人による確認・修正が必要）
- **コミット:** ecd90b4 — 2026-06-10
- **推定内容:** Pydantic や attrs ではなく Python 標準の `@dataclass` を使用。外部依存を最小化する設計方針と推定される。

#### ADR-001: JSON フィールド追加時のマイグレーション方針

- **決定:** 新フィールド追加は「コード側フォールバック（既存 JSON 変更なし）」で後方互換を確保する
- **理由:** 既存ユーザの JSON ファイルを変更するリスクを避け、実装コストも最小化できる
- **却下した代替案:** マイグレーションスクリプトによる既存ファイルへの一括書き込み（データ破損リスクがあるため却下）
- **記録日:** 2026-06-10 / **確認CR:** CR-001

---

## 4. 既存パターン・慣習

> コードベースで使われているパターンを記述する。新しい実装はこれに従う。

### エラーハンドリング

> 以下はプロジェクト横断のデフォルト原則。プロジェクト固有の規約はこの下に追記する。

```
# ── デフォルト原則（全プロジェクト共通） ──
# 1. エラーを握り潰さない: catch/except 後は必ずログ出力か再スローする
# 2. フェイルファスト: 無効な入力は処理開始前に検証し、早期リターンする
# 3. 外部境界でのみキャッチ: 内部関数はエラーを上位に伝播させる
# 4. ユーザー向けメッセージと技術詳細を分離する（内部エラーをそのまま露出しない）
# 5. 外部API・I/O呼び出しは必ず例外処理を行い、タイムアウトを設定する
# 6. ログはスタックトレース付きで出力する（エラー発生箇所を追跡可能にする）
# 7. 一時的エラー（タイムアウト・ネットワーク）はリトライ可、永続的エラー（4xx）はリトライ不可
```

（スペックアウト（工程4）で調査・記入されます）

### 非同期処理
```
# 例:
# - I/O待ちは async/await を使う
# - バックグラウンドタスクは Celery ではなく asyncio.create_task を使う
```

### テストパターン
```
# 例:
# - ユニットテストは tests/unit/ 配下
# - 統合テストは tests/integration/ 配下
# - フィクスチャは conftest.py に集約
# - モックは unittest.mock を使う（pytest-mock は使わない）
```

（スペックアウト（工程4）で調査・記入されます）

---

## 5. 禁止事項・注意事項

> 過去の問題・インシデントや強い制約から学んだルール。

```
# 例:
# ❌ mainブランチへの直接コミット禁止
# ❌ 本番DBへの直接接続（必ずread replicaを経由）
# ❌ Secrets のハードコード（必ず環境変数 or Secrets Manager）
# ⚠️ Xライブラリのバージョンを上げると Y機能が壊れる（Issue #123 参照）
```

```
# ❌ テスト実行時に実際のホームディレクトリ（~/.todo-cli/tasks.json）を参照禁止
#    → 必ず TODO_STORAGE 環境変数でテスト用パスを上書きすること（tests/test_cli.py の monkeypatch パターンに従う）
# ❌ CLIエラーを sys.exit() で直接終了禁止
#    → click.ClickException を raise すること（終了コードと出力が自動管理される）
# ❌ storage.py の _storage_path() を storage モジュール外から直接呼び出し禁止
#    → load() / save() 経由でアクセスすること
```

---

## 6. モジュール構成メモ

> 主要モジュールの役割と境界を記述する。新規実装前に参照すること。

```
# 例:
# src/
#   api/        - HTTPエンドポイント（FastAPI router）。ビジネスロジックは持たない
#   services/   - ビジネスロジック。DBに直接アクセスしない
#   repositories/ - DB操作。SQLAlchemyモデルを直接扱う
#   models/     - SQLAlchemyモデル定義
#   schemas/    - Pydanticスキーマ（リクエスト/レスポンス）
#   utils/      - 純粋関数のユーティリティ
```

```
todo-cli/
  todo/
    __init__.py   - パッケージエントリポイント（空）
    cli.py        - Click CLI グループとコマンド定義（add / list / done / delete）
                    エントリポイント: todo.cli:cli
    models.py     - Task データクラス定義（id: int, title: str, done: bool）
    storage.py    - JSON ファイルの読み書き（load / save）
                    TODO_STORAGE 環境変数でストレージパスを切り替え可
  tests/
    __init__.py   - テストパッケージ
    test_cli.py   - CLIコマンド統合テスト（click.testing.CliRunner + monkeypatch 使用）
```

---

## 7. 変更履歴

| 日付 | 更新者 | 更新内容 |
|------|--------|---------|
| 2026-06-10 | CR-001 | 初期作成 |
| 2026-06-10 | CR-001 | ADR1件追加（req より抽出）: JSONフィールド追加時マイグレーション方針 |
