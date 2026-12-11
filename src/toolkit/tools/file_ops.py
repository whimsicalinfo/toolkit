"""YAML に書かれたファイル操作（フォルダ作成・ファイルコピー・ファイル名変更）を順番に実行するツール。

使い方:
    .\\.venv\\Scripts\\python.exe -m toolkit.tools.file_ops examples/file_ops.yaml
    .\\.venv\\Scripts\\python.exe -m toolkit.tools.file_ops examples/file_ops.yaml --dry-run

YAML の書式は examples/file_ops.yaml を参照。
"""

import argparse
import shutil
import sys
from pathlib import Path
from typing import Any

from toolkit.core.io import load_yaml
from toolkit.core.logger import get_logger

logger = get_logger(__name__)

# action ごとに必須のキー
REQUIRED_KEYS: dict[str, tuple[str, ...]] = {
    "mkdir": ("path",),
    "copy": ("src", "dst"),
    "rename": ("src", "name"),
}


class TaskError(Exception):
    """タスク定義の不備や実行時の失敗を表す例外。"""


def validate_config(config: Any) -> list[dict[str, Any]]:
    """設定全体を検証し、タスクのリストを返す。不備があれば全件まとめて TaskError を送出する。"""
    if not isinstance(config, dict):
        raise TaskError("YAMLのトップレベルはマッピング（key: value）である必要があります")

    errors: list[str] = []
    if "base_dir" in config:
        base_dir = config["base_dir"]
        if not isinstance(base_dir, str) or not base_dir.strip():
            errors.append("'base_dir' はフォルダのパスを文字列で指定してください")
    # bool() で判定すると "false" などの文字列が True になってしまうため、型で厳密に検証する
    if "overwrite" in config and not isinstance(config["overwrite"], bool):
        errors.append("'overwrite' は true / false で指定してください")

    tasks = config.get("tasks")
    if not isinstance(tasks, list) or not tasks:
        errors.append("'tasks' に1件以上のタスクをリストで指定してください")
        tasks = []

    for i, task in enumerate(tasks, start=1):
        if not isinstance(task, dict):
            errors.append(f"タスク{i}: マッピング形式で指定してください")
            continue
        action = task.get("action")
        if action not in REQUIRED_KEYS:
            errors.append(f"タスク{i}: 不明な action '{action}'（{' / '.join(REQUIRED_KEYS)} のいずれか）")
            continue
        for key in REQUIRED_KEYS[action]:
            value = task.get(key)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"タスク{i} ({action}): '{key}' を文字列で指定してください")
        if action == "rename":
            name = task.get("name")
            if isinstance(name, str) and Path(name).name != name:
                errors.append(f"タスク{i} (rename): 'name' にはフォルダを含まない新しい名前のみを指定してください: {name}")
        if action == "copy" and "contents" in task and not isinstance(task["contents"], bool):
            errors.append(f"タスク{i} (copy): 'contents' は true / false で指定してください")
        if "overwrite" in task and not isinstance(task["overwrite"], bool):
            errors.append(f"タスク{i} ({action}): 'overwrite' は true / false で指定してください")

    if errors:
        raise TaskError("タスク定義に不備があります:\n  " + "\n  ".join(errors))
    return tasks


def _resolve(base_dir: Path, value: str) -> Path:
    """相対パスは base_dir 基準で解決する（絶対パスはそのまま）。"""
    path = Path(value)
    return path if path.is_absolute() else base_dir / path


def _fail(message: str, dry_run: bool) -> None:
    """実行時は TaskError を送出する。ドライラン時は前のタスクの結果がまだ存在しないことがあるため警告のみにする。"""
    if not dry_run:
        raise TaskError(message)
    logger.warning("（ドライラン）実行時はエラーになる可能性があります: %s", message)


def _overlaps(a: Path, b: Path) -> bool:
    """a と b が同じパスか、一方がもう一方の中にあるとき True を返す（シンボリックリンク・.. は解決して比較）。"""
    a, b = a.resolve(), b.resolve()
    return a == b or a.is_relative_to(b) or b.is_relative_to(a)


def _remove(path: Path) -> None:
    """上書きのために既存のファイル／フォルダを削除する。"""
    if path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink()


def do_mkdir(task: dict[str, Any], base_dir: Path, overwrite: bool, dry_run: bool) -> None:
    path = _resolve(base_dir, task["path"])
    if path.is_dir():
        logger.info("[mkdir] 既に存在するためスキップ: %s", path)
        return
    if path.exists():
        _fail(f"同名のファイルが存在するためフォルダを作成できません: {path}", dry_run)
        return
    logger.info("[mkdir] %s", path)
    if not dry_run:
        path.mkdir(parents=True)


def do_copy(task: dict[str, Any], base_dir: Path, overwrite: bool, dry_run: bool) -> None:
    src = _resolve(base_dir, task["src"])
    dst = _resolve(base_dir, task["dst"])
    if not src.exists():
        _fail(f"コピー元が見つかりません: {src}", dry_run)
        return
    # contents: false のときはフォルダだけを作り、中身（ファイル・サブフォルダ）はコピーしない
    copy_contents = task.get("contents", True)
    if src.is_file() and not copy_contents:
        logger.warning("[copy] contents はフォルダのコピーにだけ有効なため無視します: %s", src)
    if src.is_dir() and not copy_contents and dst.is_dir():
        logger.info("[copy] コピー先フォルダが既に存在するためスキップ（contents: false）: %s", dst)
        return
    # dst が既存フォルダなら、その中に同じ名前でコピーする
    if dst.is_dir() and src.is_file():
        dst = dst / src.name
    # 同じパスや一方が他方の中にある場合、上書き時の削除でコピー元が消えたり、フォルダが自身の中へ無限にコピーされたりする
    if _overlaps(src, dst):
        _fail(f"コピー元とコピー先が同じか、一方がもう一方の中にあります: {src} -> {dst}", dry_run)
        return
    if dst.exists():
        if not overwrite:
            _fail(f"コピー先が既に存在します（上書きするには overwrite: true）: {dst}", dry_run)
            return
        logger.info("[copy] 既存のコピー先を上書きします: %s", dst)

    folder_only = src.is_dir() and not copy_contents
    logger.info("[copy] %s -> %s%s", src, dst, "（フォルダのみ・中身はコピーしない）" if folder_only else "")
    if dry_run:
        return
    if dst.exists():
        _remove(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    if folder_only:
        dst.mkdir()
    elif src.is_dir():
        shutil.copytree(src, dst)
    else:
        shutil.copy2(src, dst)


def do_rename(task: dict[str, Any], base_dir: Path, overwrite: bool, dry_run: bool) -> None:
    src = _resolve(base_dir, task["src"])
    dst = src.with_name(task["name"])
    if not src.exists():
        _fail(f"変更元が見つかりません: {src}", dry_run)
        return
    if dst == src:
        logger.info("[rename] 名前が同じためスキップ: %s", src)
        return
    if dst.exists():
        if not overwrite:
            _fail(f"変更後の名前が既に存在します（上書きするには overwrite: true）: {dst}", dry_run)
            return
        logger.info("[rename] 既存のファイルを上書きします: %s", dst)

    logger.info("[rename] %s -> %s", src, dst.name)
    if dry_run:
        return
    if dst.exists():
        _remove(dst)
    src.rename(dst)


ACTIONS = {
    "mkdir": do_mkdir,
    "copy": do_copy,
    "rename": do_rename,
}


def run(config: Any, base_dir: Path, dry_run: bool = False) -> None:
    """設定を検証したうえで、タスクを上から順に実行する。失敗した時点で TaskError を送出して中断する。"""
    tasks = validate_config(config)
    base_dir = _resolve(base_dir, config.get("base_dir", "."))
    default_overwrite: bool = config.get("overwrite", False)

    logger.info("基準フォルダ: %s", base_dir.resolve())
    if dry_run:
        logger.info("ドライランモード: 実際のファイル操作は行いません")

    for i, task in enumerate(tasks, start=1):
        overwrite: bool = task.get("overwrite", default_overwrite)
        try:
            ACTIONS[task["action"]](task, base_dir, overwrite, dry_run)
        except OSError as e:
            raise TaskError(f"タスク{i} ({task['action']}) の実行に失敗しました: {e}") from e
        except TaskError as e:
            raise TaskError(f"タスク{i} ({task['action']}): {e}") from e

    logger.info("全%d件のタスクが完了しました", len(tasks))


def main() -> None:
    parser = argparse.ArgumentParser(description="YAMLに従ってフォルダ作成・ファイルコピー・ファイル名変更を行う")
    parser.add_argument("config", type=Path, help="タスクを記述したYAMLファイル")
    parser.add_argument("--dry-run", action="store_true", help="実行内容をログに出すだけで、ファイル操作は行わない")
    args = parser.parse_args()

    try:
        config = load_yaml(args.config)
        # 相対パスの基準は YAML ファイルのあるフォルダ
        run(config, args.config.resolve().parent, dry_run=args.dry_run)
    except (FileNotFoundError, ValueError, TaskError) as e:
        logger.error("%s", e)
        sys.exit(1)


if __name__ == "__main__":
    main()
