# toolkit

Python製の共通基盤＋個別ツール群。

## Requirements

- Python 3.11 以上（開発・動作確認環境: Python 3.13）

## Setup

PowerShell でリポジトリ直下に移動して実行します。

```powershell
# 1. 仮想環境の作成（複数バージョンが入っている場合は py -3.13 -m venv .venv）
python -m venv .venv

# 2. パッケージ本体と依存ライブラリのインストール（編集可能モード。[dev] は開発用のリンター等）
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

※ `pyproject.toml` にライブラリを追加したときも、手順2を再実行すれば反映されます。

## Directory Structure

```text
toolkit/
├── pyproject.toml        # パッケージ定義・依存ライブラリ管理（pip install -e . で参照）
├── .gitignore            # Gitの管理対象外リスト（.venv やキャッシュを除外）
├── README.md             # リポジトリ全体の説明書（このファイル）
├── AGENTS.md             # AI向けのコーディング規約・設計ルール・ツール追加時のチェックリスト
├── CLAUDE.md             # Claude Code 向けの説明（コマンド・構成。規約は AGENTS.md を読み込む）
├── .claude/settings.json # Claude Code の権限設定（確認なしで実行してよいコマンドなど）
├── .github/workflows/check.yml # push 時にリンター・型チェック・テストを実行する CI
├── docs/cheatsheet.md    # よく使うコマンド・VS Code 操作のメモ
├── scripts/              # 起動用バッチファイルなどの置き場
├── examples/             # ツール用の設定ファイルのサンプル
│   ├── file_ops.yaml     # file_ops のタスク定義サンプル
│   ├── outlook_mail.yaml # outlook_mail のメール定義サンプル（本文を YAML に直接書く）
│   ├── outlook_mail_template.yaml # outlook_mail のメール定義サンプル（本文をテンプレートから作る）
│   └── templates/
│       └── meeting_notice.txt # outlook_mail の本文テンプレートのサンプル（{{名前}} を置き換え）
├── tests/                # テストコード（core/ とツールの単体テスト）
│   ├── test_io.py        # core/io.py の単体テスト
│   ├── test_core_helpers.py # core/paths.py・core/cli.py の単体テスト
│   ├── test_file_ops.py  # tools/file_ops.py の単体テスト
│   └── test_outlook_mail.py # tools/outlook_mail.py の単体テスト（Outlook 操作はモックで確認）
└── src/toolkit/          # Pythonパッケージ本体
    ├── core/             # 全ツール共通の基盤モジュール
    │   ├── cli.py        # ツールの main() 用エラー処理（ログを出して終了コード 1 で終了）
    │   ├── io.py         # ファイル入出力共通化（YAML読み書き: UTF-8・キー順維持／テキスト読み込み: UTF-8）
    │   ├── logger.py     # ログ出力フォーマット統一用
    │   └── paths.py      # 相対パスの解決（YAML のあるフォルダ基準など）
    └── tools/            # 個別ツール本体
        ├── hello.py      # 疎通確認用の最小ツール
        ├── file_ops.py   # YAMLに従ってフォルダ作成・ファイルコピー・ファイル名変更を行う
        └── outlook_mail.py # YAMLの宛先・件名・本文で Outlook（クラシック）の新規メールを作成する
```

## Usage

```powershell
# 疎通確認ツールの実行
.\.venv\Scripts\python.exe -m toolkit.tools.hello

# ファイル操作ツール（YAMLの書式は examples/file_ops.yaml を参照）
# --dry-run を付けると実行内容をログに出すだけで、ファイルは変更しない
.\.venv\Scripts\python.exe -m toolkit.tools.file_ops examples/file_ops.yaml --dry-run
.\.venv\Scripts\python.exe -m toolkit.tools.file_ops examples/file_ops.yaml

# Outlook（クラシック）の新規メール作成ツール（YAMLの書式は examples/outlook_mail.yaml を参照）
# 作成画面が開くだけで、送信はしない
.\.venv\Scripts\python.exe -m toolkit.tools.outlook_mail examples/outlook_mail.yaml

# 本文をテキストファイルのテンプレートから作る場合（{{名前}} を YAML の vars で置き換える。件名も対象）
.\.venv\Scripts\python.exe -m toolkit.tools.outlook_mail examples/outlook_mail_template.yaml
```

## Test

```powershell
# 単体テストの実行
.\.venv\Scripts\python.exe -m unittest discover -s tests -v

# リンター・フォーマット確認・型チェック（GitHub に push すると CI でも同じものが実行される）
.\.venv\Scripts\python.exe -m ruff check
.\.venv\Scripts\python.exe -m ruff format --check
.\.venv\Scripts\python.exe -m mypy

# フォーマットのずれを自動で直す
.\.venv\Scripts\python.exe -m ruff format
```