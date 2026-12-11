import tempfile
import unittest
from pathlib import Path

from toolkit.core.io import load_text, load_yaml, save_yaml


class TestYamlIO(unittest.TestCase):
    def test_save_and_load_yaml(self) -> None:
        data = {
            "プロジェクト": "toolkit",
            "順番確認_b": 1,
            "順番確認_a": 2,
            "items": ["あいう", "えお"],
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "nested" / "sample.yaml"
            save_yaml(data, path)

            # 日本語が文字化けせず、キー順が維持されているか確認
            raw_text = path.read_text(encoding="utf-8")
            # 日本語がエスケープされていないか（assertIn）
            self.assertIn("プロジェクト: toolkit", raw_text)
            # 順番確認_b が 順番確認_a より前に出現しているか（assertLess）
            self.assertLess(raw_text.index("順番確認_b"), raw_text.index("順番確認_a"))

            # 読み込んだ結果が元データと一致するか確認
            loaded = load_yaml(path)
            self.assertEqual(loaded, data)

    def test_load_empty_yaml_returns_empty_dict(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "empty.yaml"
            path.write_text("", encoding="utf-8")
            # 0バイトの空ファイルを読んだときに None ではなく {} が返る仕様を確認
            self.assertEqual(load_yaml(path), {})

    def test_load_missing_yaml_raises_file_not_found(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "not_found.yaml"
            # このブロック内で指定した例外が発生すれば合格、発生しなければ不合格
            with self.assertRaises(FileNotFoundError):
                load_yaml(path)

    def test_load_invalid_yaml_raises_value_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "broken.yaml"
            # 閉じ括弧がない YAML の構文エラーは ValueError に変換される
            path.write_text("key: [1, 2\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_yaml(path)


class TestTextIO(unittest.TestCase):
    def test_load_text_utf8(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "sample.txt"
            path.write_bytes("1行目\n2行目\n".encode())
            self.assertEqual(load_text(path), "1行目\n2行目\n")

    def test_load_text_bom_and_crlf(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "bom.txt"
            # BOM 付き・CRLF のファイルでも、BOM が除去され改行が LF に揃うことを確認
            path.write_bytes("1行目\r\n2行目\r\n".encode("utf-8-sig"))
            self.assertEqual(load_text(path), "1行目\n2行目\n")

    def test_load_missing_text_raises_file_not_found(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            with self.assertRaises(FileNotFoundError):
                load_text(Path(tmpdir) / "not_found.txt")

    def test_load_non_utf8_text_raises_value_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "sjis.txt"
            path.write_bytes("日本語".encode("shift_jis"))
            with self.assertRaises(ValueError):
                load_text(path)


if __name__ == "__main__":
    unittest.main()
