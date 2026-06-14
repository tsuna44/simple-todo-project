# todo-cli リポジトリ Steering

> **このファイルについて:**
> - このリポジトリ固有の規約・パターンのみ記載する
> - プロジェクト全体の規約は `project-rulebook.md`（共通）に委ねる
> - クロスリポジトリのインタフェース規約は `project-rulebook-cross.md` に委ねる
>
> **更新ルール:**
> - Section 4（コーディング規約・既存パターン）は**追記型 Upsert**で更新する（同一 `### {テーマ}` があれば既存コードブロック末尾に追記、なければ新規サブセクション追加）
> - Section 6（禁止事項・注意事項）は**置換型 Upsert**で更新する（同一識別キーワードのルールがあれば行群を置換、なければ末尾追記）
> - Section 5（ADR）は追加型で更新する（変更履歴として保持）
> - Section 7（変更履歴）は追加型で更新する（現行通り）
> - 各エントリに更新日と理由を記載する
> - パターン中心で記述する（個別ファイルの列挙ではなく）
> - 1セクション 100〜200 行を目安に保つ
> - 認証情報・APIキーは絶対に記載しない
> - 未記入セクションは `/xddp.fill-rulebook todo-cli` を実行することで CR の記述内容をもとに自動ドラフトできます

---

## 1. リポジトリ基本情報

```
REPO_NAME: （リポジトリ名 = xddp.config.md の REPOS: キー名と一致）
LANGUAGE: （主要言語: Python / TypeScript / Go / Java / etc.）
FRAMEWORK: （フレームワーク: FastAPI / Next.js / Spring Boot / etc.）
BUILD_TOOL: （ビルドツール: pip / npm / gradle / cargo / etc.）
TEST_FRAMEWORK: （テストフレームワーク: pytest / Jest / JUnit / etc.）
ROLE: （このリポジトリの役割: REST APIサーバー / バックグラウンドジョブ / 共有ライブラリ / etc.）
```

### 主要モジュール役割

```
# 例:
# src/api/       - HTTPエンドポイント（ルーティング・バリデーション）。ビジネスロジックは持たない
# src/services/  - ビジネスロジック。DBに直接アクセスしない
# src/repos/     - DB操作。モデルを直接扱う
# src/models/    - データモデル定義
# src/schemas/   - リクエスト/レスポンス スキーマ
```

（このリポジトリの主要モジュールとその役割をここに記述する）

---

## 2. アーキテクチャ概要

### ディレクトリ構造ルール

```
# 例:
# src/
#   {domain}/          - ドメイン単位でディレクトリを切る
#     routes.py        - FastAPI router
#     service.py       - ビジネスロジック
#     repository.py    - DB操作
#     schemas.py       - Pydantic スキーマ
# tests/
#   unit/              - ユニットテスト
#   integration/       - 統合テスト
```

（このリポジトリのディレクトリ構造ルールをここに記述する）

### 主要コンポーネント依存関係

```
# 例:
# routes → services → repositories → models
# routes → schemas（バリデーション）
# ※ routes から repositories への直接アクセス禁止（services を経由すること）
```

（このリポジトリのコンポーネント依存関係をここに記述する）

---

## 3. 命名規約

### ファイル・ディレクトリ
```
# 例:
# ソースファイル: snake_case.py
# テストファイル: test_*.py
# ディレクトリ: snake_case/
```

（このリポジトリ固有の命名規約をここに記述する）

### クラス・関数・変数
```
# 例:
# クラス: PascalCase
# 関数・メソッド: snake_case
# 定数: UPPER_SNAKE_CASE
# プライベート: _prefix
# 型エイリアス: PascalCase（例: UserId = int）
```

（このリポジトリ固有の命名規約をここに記述する）

### DB・API
```
# 例:
# テーブル名: snake_case（複数形）
# カラム名: snake_case
# APIエンドポイント: /kebab-case/{id}
# イベント名: {entity}.{action}（例: task.created）
```

（このリポジトリ固有の DB・API 命名規約をここに記述する）

---

## 4. コーディング規約・既存パターン

> コードベースで使われているパターンを記述する。新しい実装はこれに従う。

### このリポジトリ固有のエラーハンドリング

CLI コマンドのエラーは `click.ClickException` を使用する（`click.echo("Error: ...", err=True)` の直接呼び出しは避ける）。  
`ClickException` は自動的に `Error: {message}` 形式で標準エラー出力に出力される。

### 日時依存処理の thin wrapper パターン

`datetime.date.today()` 等の副作用を持つ処理は、cli.py 内で thin wrapper 関数として分離する。

```python
# ✅ 正しいパターン（CR-001 で採用）
def _get_today() -> datetime.date:
    return datetime.date.today()

# テスト時は以下でモック可能:
# with mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 15)):
#     result = runner.invoke(cli, ["overdue"])
```

同様に：外部API呼び出し・乱数生成等の副作用処理も thin wrapper で分離することでテストが容易になる。  
（出典: LL-001, CR-001）

### dataclass フィールドのシリアライズ（None 除外パターン）

```python
# ✅ 正しい: None のみ除外（done=False・0・"" は保持される）
data = {k: v for k, v in vars(task).items() if v is not None}

# ❌ 誤り: falsy 値（False・0・""）も除外されてしまう
# data = {k: v for k, v in vars(task).items() if v}
```

bool 型フィールドを含む dataclass では `if v is not None` を必ず使うこと。  
（出典: LL-002, CR-001）

### テストパターン

```python
# pytest + Click CLI テスト
from click.testing import CliRunner
from unittest import mock

runner = CliRunner()

# 日付依存コマンドのテスト: _get_today をモックして境界値を確認
with mock.patch("todo.cli._get_today", return_value=datetime.date(2026, 6, 15)):
    result = runner.invoke(cli, ["overdue"])
    assert result.exit_code == 0
```

- テストは `tests/test_cli.py` に集約する
- 日時・ファイルシステム以外の外部依存は `mock.patch` でモックする
- `mock.patch` のパスは呼び出し元モジュールのパスを指定すること（例: `todo.cli._get_today`、`datetime.date.today` を直接 patch しても有効にならない）  
（出典: LL-001, CR-001）

---

## 5. アーキテクチャ決定記録（ADR）

> このリポジトリに固有の設計判断を記録する。
> プロジェクト全体の ADR は `project-rulebook.md` に記載する。

<!-- ADRエントリのフォーマット:
### ADR-NNN: （タイトル）
- **決定:** （採用した方式）
- **理由:** （なぜこの方式を選んだか）
- **却下した代替案:** （なぜ却下したか）
- **記録日:** 2026-06-10 / **更新CR:** CR-001
-->

### ADR-001: due_date 判定に _get_today() ヘルパーを導入（CR-001）
- **決定:** `datetime.date.today()` を直接呼び出さず、`_get_today()` 関数を cli.py に追加して薄くラップする
- **理由:** テスト時に `mock.patch("todo.cli._get_today")` で当日境界値を固定できるようにするため（SP-006-001.002）
- **却下した代替案:** `list_tasks(today=None)` の引数注入方式（Click コマンド関数のシグネチャ変更が必要で複雑になる）
- **記録日:** 2026-06-13 / **更新CR:** CR-001

### ADR-002: save() の None フィルタに `if v is not None` を採用（CR-001）
- **決定:** `{k: v for k, v in vars(t).items() if v is not None}` で None フィールドのみ除外する
- **理由:** `done=False` 等の falsy 値を誤って除外しないため（`if v` では False も除外される）
- **却下した代替案:** `asdict()` + 後処理・明示的フィールド列挙（保守コストが高い）
- **記録日:** 2026-06-13 / **更新CR:** CR-001

---

## 6. 禁止事項・注意事項

> このリポジトリ固有の過去問題・インシデントから学んだルール。

```python
# ❌ 日時依存処理を直接埋め込む禁止（テスト不可になる）
# due_date_obj < datetime.date.today()  # NG: _get_today() 経由で行うこと
# ✅ due_date_obj < _get_today()  # OK（出典: LL-001, CR-001）

# ❌ dataclass のフィールドフィルタリングで if v を使う禁止
# {k: v for k, v in vars(t).items() if v}  # NG: done=False 等が除外される
# ✅ {k: v for k, v in vars(t).items() if v is not None}  # OK（出典: LL-002, CR-001）

# ⚠️ Task.due_date は Optional[str]（datetime.date 型ではない）
# 比較時は必ず datetime.date.fromisoformat(t.due_date) に変換してから比較すること
# （SP-006-001.001: 文字列として保存し、比較時のみ変換）
```

---

## 7. 変更履歴

| 日付 | 更新CR | 更新内容 |
|------|--------|---------|
| 2026-06-10 | CR-001 | 初期作成 |
| 2026-06-14 | CR-001 | §4 コーディングパターン追加（thin wrapper / if v is not None / テストパターン）。§5 ADR-001・ADR-002 追加。§6 禁止事項追加。（出典: LL-001〜LL-005） |
