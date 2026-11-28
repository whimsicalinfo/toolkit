# Coding Rules

- 共通処理は `src/toolkit/core/` 配下から絶対インポートで使用する（例: `from toolkit.core import logger`）
- 個別ツールは `src/toolkit/tools/` 配下に作成する
- ファイルパス操作は `pathlib.Path` を使用する
- `core/` 配下の関数・クラスには型ヒントと簡潔な Docstring を記述する
