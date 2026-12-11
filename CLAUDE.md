# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

コーディング規約・設計ルール・ツール追加時のチェックリストは AGENTS.md に集約されている（重複を避けるためここでは再掲しない）。必ず従うこと。

@AGENTS.md

## Commands

Windows + PowerShell 環境。Python は常に `.venv` のものを明示パスで呼ぶ（Python 3.11 以上、開発環境は 3.13）。

```powershell
# セットアップ / 依存の再反映（pyproject.toml の dependencies 変更後も再実行）
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"

# 変更後のチェック（CI の .github/workflows/check.yml と同じ内容）
.\.venv\Scripts\python.exe -m ruff check
.\.venv\Scripts\python.exe -m ruff format --check
.\.venv\Scripts\python.exe -m mypy
.\.venv\Scripts\python.exe -m unittest discover -s tests -v

# 単一ファイル / 単一テストケース（tests/ はパッケージなのでドット区切りで指定可能）
.\.venv\Scripts\python.exe -m unittest tests.test_io -v
.\.venv\Scripts\python.exe -m unittest tests.test_io.TestYamlIO.test_load_empty_yaml_returns_empty_dict -v

# ツールの実行（各ツールはモジュールとして -m で起動する。使い方は README の Usage）
.\.venv\Scripts\python.exe -m toolkit.tools.hello
```

テストは pytest ではなく標準の `unittest`。

## Architecture

- `src/` レイアウトのパッケージ `toolkit`。`pip install -e .` で editable インストールされている前提なので、`toolkit.core...` の絶対インポートがテスト・ツールの両方からそのまま通る（`sys.path` 操作は不要）。
- `toolkit.core` = 全ツール共通の基盤、`toolkit.tools` = 個別ツール。依存方向は `tools → core` のみ。
  - `core/io.py`: YAML 読み書き・テキスト読み込み / `core/logger.py`: 共通ロガー / `core/paths.py`: 相対パス解決 / `core/cli.py`: ツールの main() 用エラー処理
- 各ツールはモジュール単位で `main()` を持ち、`if __name__ == "__main__": main()` で起動する。新しいツールの雛形には `file_ops.py`（YAML 検証・dry-run・テストあり）を参考にする。
- 各関数の詳しい仕様は docstring とテスト（`tests/`）が正。ツールの設定書式は `examples/` のサンプル YAML のコメントが正。
- `scripts/` は起動用バッチファイル等の置き場（現在は空）。

## Notes

- README・コメント・ログメッセージ・テストのコメントは日本語で書かれている。既存のスタイルに合わせること。
- テストモジュールは `setUpModule` で `logging.disable(logging.WARNING)` してツールのログを抑制している。ログ内容を検証するテストを書くときは一時的に解除すること。
- README（人間向けの使い方・構成図）と `docs/cheatsheet.md`（人間向けのコマンド／VS Code 操作メモ）は、構成やコマンドを変えたら更新する。
