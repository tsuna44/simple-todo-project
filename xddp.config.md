# XDDP プロジェクト設定

---

## 成果物ディレクトリ設定

```
XDDP_DIR: xddp
```

```
DOCS_DIR: baseline_docs
```

```
CR_PREFIX: CR
```

---

## 0. リポジトリ設定

```
REPOS:
  todo-cli: todo-cli
```

シングルリポジトリ構成（`cross/` 成果物は生成しない）。

---

## 1. スペックアウト設定

```
SPECOUT_INCLUDE_EXTENSIONS: .py
```

```
SPECOUT_DIAGRAM_LEVEL: standard
```

```
SPECOUT_SEQUENCE_LEVELS: module, class
```

---

## 2. レビュー設定

```
REVIEW_MAX_ROUNDS:
  ANA: 2
  CRS: 2
  SPO: 2
  DSN: 2
  CHD: 2
  TSP: 2
  SPEC: 2
```

---

## 3. テスト設定

```
TEST_FRAMEWORK: pytest
```

```
MIN_COVERAGE: 80
```

```
TEST_COVERAGE_TARGET: C1
```

```
TEST_BOUNDARY_VALUES: true
```

```
TEST_REGRESSION: true
```
