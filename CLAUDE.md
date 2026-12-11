# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

コーディング規約・設計ルールは AGENTS.md に集約されている（重複を避けるためここでは再掲しない）。必ず従うこと。

@AGENTS.md

## Commands

Windows + PowerShell 環境。Python は常に `.venv` のものを明示パスで呼ぶ（Python 3.11 以上、開発環境は 3.13）。

```powershell
# セットアップ / 依存の再反映（pyproject.toml の dependencies 変更後も再実行）
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .

# 全テスト
.\.venv\Scripts\python.exe -m unittest discover -s tests -v

# 単一ファイル / 単一テストケース（tests/ はパッケージなのでドット区切りで指定可能）
.\.venv\Scripts\python.exe -m unittest tests.test_io -v
.\.venv\Scripts\python.exe -m unittest tests.test_io.TestYamlIO.test_load_empty_yaml_returns_empty_dict -v

# ツールの実行（各ツールはモジュールとして -m で起動する）
.\.venv\Scripts\python.exe -m toolkit.tools.hello
```

リンター・フォーマッター・型チェッカーは未導入。テストは pytest ではなく標準の `unittest`。

## Architecture

- `src/` レイアウトのパッケージ `toolkit`。`pip install -e .` で editable インストールされている前提なので、`toolkit.core...` の絶対インポートがテスト・ツールの両方からそのまま通る（`sys.path` 操作は不要）。
- `toolkit.core` = 全ツール共通の基盤、`toolkit.tools` = 個別ツール。依存方向は `tools → core` のみ。各ツールはモジュール単位で `main()` を持ち、`if __name__ == "__main__": main()` で起動する（`hello.py` が最小の雛形）。
- `core/logger.get_logger` はロガー名ごとにハンドラを一度だけ付ける（重複出力防止）。ツール側ではモジュールレベルで `logger = get_logger(__name__)` とする。
- `core/io` の YAML 仕様（テストで固定されている挙動）:
  - 読み込みは `safe_load`。空ファイルは `None` ではなく `{}` を返す。存在しないパスは `FileNotFoundError`、構文エラーは `ValueError` に変換。
  - 書き出しは UTF-8・`allow_unicode=True`（日本語をエスケープしない）・`sort_keys=False`（キー順維持）・改行は LF 固定（Windows での CRLF 差分防止）。親ディレクトリは自動作成し、書き出したパスを返す。
- `core/io.load_text` はテキスト読み込み。UTF-8（BOM 付きも可、BOM は除去）・改行は LF に揃える。存在しないパスは `FileNotFoundError`、UTF-8 で読めない場合は `ValueError`。
- `core/config.py` は設定読み込み用の予定地で、現在は空。
- `scripts/` は起動用バッチファイル等の置き場（現在は空）。

## Notes

- README・コメント・ログメッセージ・テストのコメントは日本語で書かれている。既存のスタイルに合わせること。
- `docs/cheatsheet.md` は人間向けのコマンド／VS Code 操作メモ。README のディレクトリ構成図とあわせ、構成やコマンドを変えたら更新を検討する。
