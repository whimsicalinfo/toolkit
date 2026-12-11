# Coding Rules

## Architecture
- 共通処理は `src/toolkit/core/` 配下から絶対インポートで使用する
- 個別ツールは `src/toolkit/tools/` 配下に作成する
- 2つ以上のツールで同じ処理が必要になったら、ツール内に複製せず `core/` に切り出す

## Core Usage
- ログ出力は `print()` ではなく `toolkit.core.logger.get_logger` を使用する
- YAML の読み書きは直接 `yaml` モジュールを使わず、`toolkit.core.io` の `load_yaml` / `save_yaml` を使用する
- テキストファイルの読み込みは `toolkit.core.io.load_text` を使用する
- 相対パスの解決は `toolkit.core.paths.resolve_path` を使用する
- ツールの `main()` のエラー処理は `toolkit.core.cli.exit_on_error` を使用する
- ファイルパス操作は `pathlib.Path` を使用する（`core/` の関数引数は `str | Path` を許容し、内部で `Path` に正規化する）

## Tool Checklist（ツールを追加・変更するとき）
- 設定は YAML で受け取り、YAML 内の相対パスは「YAML ファイルのあるフォルダ」を基準に解決する
- 設定は実行前に全件検証し、不備はまとめて報告する（1件でも不備があれば何も実行しない）
- 真偽値は `bool()` で変換せず `isinstance(value, bool)` で検証する（`"false"` が True になるのを防ぐ）
- ツール固有の例外クラスを定義し、`exit_on_error` に渡して終了コード 1 で終了させる
- ファイルの削除・上書きなど取り消せない操作を行うツールには `--dry-run` を用意し、上書きは既定で禁止にする
- `examples/` に書式を説明するコメント付きのサンプル YAML を置き、サンプルが検証を通ることをテストする
- 外部アプリ（Outlook など）を操作する部分は `unittest.mock` で差し替えてテストする
- `.claude/settings.json` の `permissions` に、そのツールの実行を allow（安全な実行）/ ask（ファイル変更や外部アプリ操作）のどちらにするか追記する
- README の Directory Structure と Usage、`docs/cheatsheet.md` を更新する

## Quality & Testing
- `core/` 配下の関数・クラスには型ヒントと簡潔な Docstring を記述する
- `core/` やツールに機能を追加・変更した場合は `tests/` に `unittest` の単体テストを追加する
- 不具合を直すときは、先にその不具合を再現するテストを追加し、失敗することを確認してから修正する
- 変更後は以下がすべて通ることを確認する（CI でも同じものを実行している）
  ```powershell
  .\.venv\Scripts\python.exe -m ruff check
  .\.venv\Scripts\python.exe -m ruff format --check
  .\.venv\Scripts\python.exe -m mypy
  .\.venv\Scripts\python.exe -m unittest discover -s tests -v
  ```
- 整形のずれは `.\.venv\Scripts\python.exe -m ruff format` で直す

## Dependencies
- 外部ライブラリを追加する場合は `pyproject.toml` の `dependencies` に記載し、`.\.venv\Scripts\python.exe -m pip install -e ".[dev]"` で反映する
- 開発時のみ使うもの（リンター等）は `[project.optional-dependencies]` の `dev` に記載する
