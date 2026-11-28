# Coding Rules

## Architecture
- 共通処理は `src/toolkit/core/` 配下から絶対インポートで使用する
- 個別ツールは `src/toolkit/tools/` 配下に作成する

## Core Usage
- ログ出力は `print()` ではなく `toolkit.core.logger.get_logger` を使用する
- YAML の読み書きは直接 `yaml` モジュールを使わず、`toolkit.core.io` の `load_yaml` / `save_yaml` を使用する
- ファイルパス操作は `pathlib.Path` を使用する（`core/` の関数引数は `str | Path` を許容し、内部で `Path` に正規化する）

## Quality & Testing
- `core/` 配下の関数・クラスには型ヒントと簡潔な Docstring を記述する
- `core/` に機能を追加・変更した場合は `tests/` に `unittest` の単体テストを追加し、以下で全テストが通ることを確認する
  ```powershell
  .\.venv\Scripts\python.exe -m unittest discover -s tests -v
  ```

## Dependencies
- 外部ライブラリを追加する場合は `pyproject.toml` の `dependencies` に記載し、`.\.venv\Scripts\python.exe -m pip install -e .` で反映する