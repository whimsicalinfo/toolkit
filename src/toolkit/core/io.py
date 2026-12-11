from pathlib import Path
from typing import Any

import yaml

# PathLike = str | Path と入口での Path(path) 変換
# Python 3.10以降で使える型エイリアスとユニオン型（A | B）です。
# 呼び出し側（人間やAI）が文字列 "a/b.yaml" で渡しても 
# Path("a/b.yaml") で渡しても受け取れるようにしつつ、関数内部では最初に Path(path) へ正規化することで、
# 後続の処理をすべて pathlib ベースに統一しています。
PathLike = str | Path


def load_yaml(path: PathLike) -> Any:
    # UTF-8のYAMLファイルを安全に読み込む。空ファイルの場合は空のdictを返す。
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"YAMLファイルが見つかりません: {file_path.resolve()}")

    try:
        with file_path.open("r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
    except yaml.YAMLError as e:
        raise ValueError(f"YAMLの構文エラー ({file_path.resolve()}): {e}") from e

    return {} if data is None else data


def load_text(path: PathLike) -> str:
    """UTF-8 のテキストファイルを読み込んで文字列で返す。

    BOM 付き UTF-8 も読める（BOM は除去する）。改行は CRLF / LF のどちらでも LF に揃える。
    存在しないパスは FileNotFoundError、UTF-8 として読めない場合は ValueError を送出する。
    """
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"テキストファイルが見つかりません: {file_path.resolve()}")

    try:
        # newline=None（既定）のため、読み込み時に CRLF は LF に変換される
        with file_path.open("r", encoding="utf-8-sig") as f:
            return f.read()
    except UnicodeDecodeError as e:
        raise ValueError(f"UTF-8 として読み込めません ({file_path.resolve()}): {e}") from e


def save_yaml(data: Any, path: PathLike) -> Path:
    # データをUTF-8のYAMLファイルとして書き出す。親ディレクトリがなければ作成する。
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)

    # Windows環境ではデフォルトの改行コードが CRLF（\r\n）になりますが、newline="\n" を明示して LF に揃えています。
    # Git管理するYAMLファイルでOS差による無意味な差分が出るのを防ぐ目的です。
    with file_path.open("w", encoding="utf-8", newline="\n") as f:
        yaml.safe_dump(
            data,
            f,
            allow_unicode=True,
            sort_keys=False,
            indent=2,
        )

    # 書き出し後に呼び出し側でパスを使って操作ができるようにしている
    return file_path