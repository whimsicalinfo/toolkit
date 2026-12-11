import logging
import unittest
from pathlib import Path

from toolkit.core.cli import exit_on_error
from toolkit.core.paths import resolve_path


class TestResolvePath(unittest.TestCase):
    def test_relative_path_joined_to_base_dir(self) -> None:
        self.assertEqual(resolve_path("sub/a.txt", "base"), Path("base/sub/a.txt"))

    def test_absolute_path_returned_as_is(self) -> None:
        absolute = Path.cwd() / "a.txt"
        self.assertEqual(resolve_path(absolute, "base"), absolute)


class ToolError(Exception):
    pass


class TestExitOnError(unittest.TestCase):
    def setUp(self) -> None:
        # テスト中に ERROR ログが表示されないよう、出力先を持たないロガーを使う
        self.logger = logging.getLogger("test_exit_on_error")
        self.logger.propagate = False
        self.logger.addHandler(logging.NullHandler())

    def test_expected_errors_exit_with_code_1(self) -> None:
        # FileNotFoundError / ValueError と、引数で指定したツール固有の例外は終了コード 1 で終了する
        for error in (FileNotFoundError("x"), ValueError("x"), ToolError("x")):
            with self.subTest(error=type(error).__name__):
                with self.assertRaises(SystemExit) as cm:
                    with exit_on_error(self.logger, ToolError):
                        raise error
                self.assertEqual(cm.exception.code, 1)

    def test_unexpected_error_propagates(self) -> None:
        # 想定外の例外は握りつぶさずにそのまま送出する
        with self.assertRaises(KeyError):
            with exit_on_error(self.logger, ToolError):
                raise KeyError("x")

    def test_no_error_does_nothing(self) -> None:
        with exit_on_error(self.logger):
            pass


if __name__ == "__main__":
    unittest.main()
