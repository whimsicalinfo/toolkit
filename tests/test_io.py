import tempfile
import unittest
from pathlib import Path

from toolkit.core.io import load_yaml, save_yaml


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


if __name__ == "__main__":
    unittest.main()