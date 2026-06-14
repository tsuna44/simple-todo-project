# todo モジュール 制約・注意事項

> 更新ルール: 同一エントリは Upsert（[CK-NNN] で識別）。廃止エントリは削除可。出典は（CR-NNN）で記録。

## 既知の制約・落とし穴

### [CK-001] Task(**item) アンパックには due_date のデフォルト値が必須
**対象:** `todo/storage.py:load()` / `todo/models.py:Task`  
**内容:** `storage.load()` は `Task(**item)` で JSON 辞書をアンパックする。`Task` dataclass に `due_date=None` デフォルト値がなければ、既存 JSON（`due_date` キーなし）の読み込みで `TypeError` が発生する。  
**回避策:** `models.py` に `due_date: Optional[str] = None` を追加することが必須。`models.py` の変更を `storage.py` / `cli.py` より先に適用すること（実装順序制約）。  
**出典:** CR-001 / SPO-CR-001 §5.6 / 発見日: 2026-06-13

### [CK-002] save() の vars(t) フィルタリングで `if v is not None` を使うこと
**対象:** `todo/storage.py:save()`  
**内容:** `vars(t)` で Task 全フィールドを辞書化して JSON 保存する際、`if v`（falsy 除外）ではなく `if v is not None`（None のみ除外）を使わないと `done=False` 等の falsy 値が除外されてデータが壊れる。  
**回避策:** `{k: v for k, v in vars(t).items() if v is not None}` パターンを使う。コードコメントに「`if v` ではない（False・0・空文字列を除外しない）」と明記すること。  
**出典:** CR-001 / SPO-CR-001 §5.6 / CHD-CR-001 §8 気づき#3 / 発見日: 2026-06-13

## 仕様上の暗黙の前提

### [CK-003] Task.due_date は文字列（Optional[str]）であり datetime.date 型ではない
**前提:** `Task.due_date` フィールドは YYYY-MM-DD 形式の文字列として保存される。`datetime.date` 型への変換は比較時のみ行い、`Task` オブジェクト内・JSON 内は常に文字列。  
**理由:** JSON シリアライズを単純化するため（`datetime.date` は JSON 非対応）。比較時は `datetime.date.fromisoformat(t.due_date) < _get_today()` で型安全な比較を行う（SP-006-001.001）。  
**出典:** CR-001 / CRS SP-006-001.001

## パフォーマンス・非機能特性

### [CK-004] 日時取得処理は _get_today() を介してモック可能にすること（必須制約）
**観察:** `datetime.date.today()` を cli.py 内に直接埋め込むと、テスト時に当日境界値（`due_date == today`）の検証が不可能になる。`mock.patch("todo.cli._get_today")` を使った境界値テストが SP-006-001.002 で必須要件。  
**示唆:** `datetime.date.today()` を含む日時取得処理は `_get_today()` ラッパー経由で呼び出すこと。新規コマンドで日時比較を追加する場合も `_get_today()` を再利用すること。`_validate_due_date()` 内も同様（過去日付検証に `_get_today()` を使用）。  
**出典:** CR-001 / SPO-CR-001 §5.6（必須制約）/ DSN-CR-001 §6 気づき#1
