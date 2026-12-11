import logging
import sys
from collections.abc import Iterator
from contextlib import contextmanager


@contextmanager
def exit_on_error(logger: logging.Logger, *error_types: type[Exception]) -> Iterator[None]:
    """ツールの main() 用。想定内のエラーをログに出し、終了コード 1 で終了する。

    FileNotFoundError・ValueError（core.io の読み込み失敗）は常に対象。ツール固有の例外は error_types で追加する。
    想定外の例外はそのまま送出する（スタックトレースを残して原因を追えるようにするため）。

    使い方:
        with exit_on_error(logger, TaskError):
            run(...)
    """
    handled: tuple[type[Exception], ...] = (FileNotFoundError, ValueError, *error_types)
    try:
        yield
    except handled as e:
        logger.error("%s", e)
        sys.exit(1)
