from pathlib import Path

from toolkit.core.io import PathLike


def resolve_path(value: PathLike, base_dir: PathLike) -> Path:
    """相対パスは base_dir を基準に解決したパスを返す。絶対パスはそのまま返す。

    YAML に書かれたパスを「YAML ファイルのあるフォルダ」基準で解決するときなどに使う。
    """
    path = Path(value)
    return path if path.is_absolute() else Path(base_dir) / path
