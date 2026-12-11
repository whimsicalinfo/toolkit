# よく使うコマンド＆操作集

このリポジトリ（PowerShell + `.venv` 環境）で頻繁に使うコマンドと VS Code 操作のメモ。

## Python・仮想環境（`.venv`）

```powershell
# PCに入っているPythonのバージョン一覧を確認
py -0

# バージョンを指定して仮想環境を作成
py -3.13 -m venv .venv

# 仮想環境のPythonバージョン確認
.\.venv\Scripts\python.exe --version

# パッケージ本体と依存ライブラリ（pyproject.toml。[dev] は開発用のリンター等）をインストール／再反映
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"

# ローカルの toolkit が正しく参照されているか確認
.\.venv\Scripts\python.exe -c "import toolkit; print(toolkit.__file__)"

# 仮想環境を作り直すために削除（PowerShell）
Remove-Item -Recurse -Force .venv -ErrorAction SilentlyContinue
```

## 実行・テスト

```powershell
# 個別ツールをモジュールとして実行
.\.venv\Scripts\python.exe -m toolkit.tools.hello

# YAMLに従ってフォルダ作成・ファイルコピー・ファイル名変更（書式は examples/file_ops.yaml）
# まず --dry-run で実行内容だけ確認してから、本実行する
.\.venv\Scripts\python.exe -m toolkit.tools.file_ops examples/file_ops.yaml --dry-run
.\.venv\Scripts\python.exe -m toolkit.tools.file_ops examples/file_ops.yaml

# Outlook（クラシック）の新規メールを作成（送信はしない）
# 本文を YAML に直接書く場合 / テキストのテンプレートから作る場合（{{名前}} を vars で置き換え）
.\.venv\Scripts\python.exe -m toolkit.tools.outlook_mail examples/outlook_mail.yaml
.\.venv\Scripts\python.exe -m toolkit.tools.outlook_mail examples/outlook_mail_template.yaml

# 特定のテストファイルだけ実行
.\.venv\Scripts\python.exe -m unittest tests.test_file_ops -v

# tests/ 配下の単体テストを一括実行（詳細表示）
.\.venv\Scripts\python.exe -m unittest discover -s tests -v

# リンター（問題点の指摘）／ --fix を付けると直せるものは自動で直す
.\.venv\Scripts\python.exe -m ruff check
.\.venv\Scripts\python.exe -m ruff check --fix

# フォーマット（見た目の整形）の確認／自動整形
.\.venv\Scripts\python.exe -m ruff format --check
.\.venv\Scripts\python.exe -m ruff format

# 型チェック
.\.venv\Scripts\python.exe -m mypy
```

## Git

```powershell
# リポジトリを初回取得（クローン）
git clone https://github.com/whimsicalinfo/toolkit.git

# 変更・未追跡ファイルの状態確認
git status

# 変更差分のテキスト確認（終了するときは q キー）
git diff

# 変更をすべてステージング → コミット → GitHubへ反映
git add .
git commit -m ""
git push
```

## VS Code ショートカット・操作

| 操作 | ショートカット / 手順 | 用途 |
| :--- | :--- | :--- |
| ソース管理パネルを開く | `Ctrl + Shift + G` | 変更ファイル一覧の確認・グラフィカルな差分（diff）比較 |
| コマンドパレットを開く | `Ctrl + Shift + P` | 各種設定の呼び出し（例: `Python: Select Interpreter` で `.venv` 切替） |
| Markdown プレビュー | `Ctrl + Shift + V` | `README.md` やこのファイルの表示崩れ確認 |
| 保存 | `Ctrl + S` | 編集中のファイルを保存 |
| 全選択 | `Ctrl + A` | ファイル全体を差し替えるときの選択 |

※ ソース管理パネルで変更ファイル（`M`）をクリックすると、左に旧版・右に新版が並んで差分を確認できます（右上の「`...`」から「インライン ビュー」へ切替可能）。