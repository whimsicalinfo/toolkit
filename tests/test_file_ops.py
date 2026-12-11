import logging
import tempfile
import unittest
from pathlib import Path

from toolkit.core.io import load_yaml
from toolkit.tools.file_ops import TaskError, run, validate_config


def setUpModule() -> None:
    # テスト中はツールの INFO / WARNING ログを出さない（テスト結果を読みやすくするため）
    logging.disable(logging.WARNING)


def tearDownModule() -> None:
    logging.disable(logging.NOTSET)


class TestValidateConfig(unittest.TestCase):
    def test_valid_config_returns_tasks(self) -> None:
        config = {"tasks": [{"action": "mkdir", "path": "a"}]}
        self.assertEqual(validate_config(config), config["tasks"])

    def test_missing_tasks_raises(self) -> None:
        with self.assertRaises(TaskError):
            validate_config({})

    def test_unknown_action_raises(self) -> None:
        with self.assertRaises(TaskError):
            validate_config({"tasks": [{"action": "delete", "path": "a"}]})

    def test_missing_required_key_raises(self) -> None:
        with self.assertRaises(TaskError):
            validate_config({"tasks": [{"action": "copy", "src": "a"}]})

    def test_contents_not_bool_raises(self) -> None:
        with self.assertRaises(TaskError):
            validate_config({"tasks": [{"action": "copy", "src": "a", "dst": "b", "contents": "no"}]})

    def test_overwrite_not_bool_raises(self) -> None:
        # "false" のような文字列は bool() で True になり上書きされてしまうため、true / false 以外は拒否する
        for config in (
            {"overwrite": "false", "tasks": [{"action": "mkdir", "path": "a"}]},
            {"tasks": [{"action": "mkdir", "path": "a", "overwrite": "no"}]},
        ):
            with self.subTest(config=config):
                with self.assertRaises(TaskError):
                    validate_config(config)

    def test_base_dir_not_string_raises(self) -> None:
        for base_dir in (123, "", None, ["a"]):
            with self.subTest(base_dir=base_dir):
                with self.assertRaises(TaskError):
                    validate_config({"base_dir": base_dir, "tasks": [{"action": "mkdir", "path": "a"}]})

    def test_invalid_top_level_and_task_reported_together(self) -> None:
        # トップレベルとタスクの不備はまとめて報告される
        with self.assertRaises(TaskError) as cm:
            validate_config({"overwrite": "yes", "base_dir": 1, "tasks": [{"action": "mkdir"}]})
        message = str(cm.exception)
        for key in ("'overwrite'", "'base_dir'", "'path'"):
            self.assertIn(key, message)

    def test_rename_name_with_folder_raises(self) -> None:
        # name にフォルダを含めると移動になってしまうため拒否する
        with self.assertRaises(TaskError):
            validate_config({"tasks": [{"action": "rename", "src": "a.txt", "name": "sub/b.txt"}]})


class TestRun(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        (self.base / "a.txt").write_text("hello", encoding="utf-8")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_mkdir_copy_rename_in_order(self) -> None:
        config = {
            "tasks": [
                {"action": "mkdir", "path": "out/sub"},
                {"action": "copy", "src": "a.txt", "dst": "out/sub"},
                {"action": "rename", "src": "out/sub/a.txt", "name": "b.txt"},
            ]
        }
        run(config, self.base)
        self.assertEqual((self.base / "out/sub/b.txt").read_text(encoding="utf-8"), "hello")
        self.assertFalse((self.base / "out/sub/a.txt").exists())
        # コピー元は残る
        self.assertTrue((self.base / "a.txt").exists())

    def test_copy_without_overwrite_raises_when_dst_exists(self) -> None:
        (self.base / "b.txt").write_text("old", encoding="utf-8")
        config = {"tasks": [{"action": "copy", "src": "a.txt", "dst": "b.txt"}]}
        with self.assertRaises(TaskError):
            run(config, self.base)
        self.assertEqual((self.base / "b.txt").read_text(encoding="utf-8"), "old")

    def test_copy_with_overwrite_replaces_dst(self) -> None:
        (self.base / "b.txt").write_text("old", encoding="utf-8")
        config = {"overwrite": True, "tasks": [{"action": "copy", "src": "a.txt", "dst": "b.txt"}]}
        run(config, self.base)
        self.assertEqual((self.base / "b.txt").read_text(encoding="utf-8"), "hello")

    def test_copy_directory(self) -> None:
        (self.base / "dir").mkdir()
        (self.base / "dir/x.txt").write_text("x", encoding="utf-8")
        run({"tasks": [{"action": "copy", "src": "dir", "dst": "dir2"}]}, self.base)
        self.assertTrue((self.base / "dir2/x.txt").exists())

    def test_copy_directory_without_contents(self) -> None:
        (self.base / "dir/sub").mkdir(parents=True)
        (self.base / "dir/x.txt").write_text("x", encoding="utf-8")
        run({"tasks": [{"action": "copy", "src": "dir", "dst": "dir2", "contents": False}]}, self.base)
        # フォルダだけ作られ、中身は空
        self.assertTrue((self.base / "dir2").is_dir())
        self.assertEqual(list((self.base / "dir2").iterdir()), [])

    def test_copy_directory_without_contents_skips_existing_dst(self) -> None:
        (self.base / "dir").mkdir()
        (self.base / "dir2").mkdir()
        (self.base / "dir2/keep.txt").write_text("keep", encoding="utf-8")
        config = {"overwrite": True, "tasks": [{"action": "copy", "src": "dir", "dst": "dir2", "contents": False}]}
        run(config, self.base)
        # 既存フォルダの中身は消さない
        self.assertTrue((self.base / "dir2/keep.txt").exists())

    def test_copy_onto_itself_with_overwrite_keeps_src(self) -> None:
        # コピー先がコピー元と同じになる指定は、上書き時の削除でコピー元が消えるためエラーにする
        config = {"overwrite": True, "tasks": [{"action": "copy", "src": "a.txt", "dst": "."}]}
        with self.assertRaises(TaskError):
            run(config, self.base)
        self.assertEqual((self.base / "a.txt").read_text(encoding="utf-8"), "hello")

    def test_copy_directory_into_itself_raises(self) -> None:
        (self.base / "dir").mkdir()
        with self.assertRaises(TaskError):
            run({"tasks": [{"action": "copy", "src": "dir", "dst": "dir/inner"}]}, self.base)
        self.assertFalse((self.base / "dir/inner").exists())

    def test_copy_into_parent_of_src_with_overwrite_keeps_src(self) -> None:
        # コピー先がコピー元を含むフォルダの場合、上書き時の削除でコピー元ごと消えるためエラーにする
        (self.base / "dir/sub").mkdir(parents=True)
        (self.base / "dir/sub/x.txt").write_text("x", encoding="utf-8")
        config = {"overwrite": True, "tasks": [{"action": "copy", "src": "dir/sub", "dst": "dir"}]}
        with self.assertRaises(TaskError):
            run(config, self.base)
        self.assertTrue((self.base / "dir/sub/x.txt").exists())

    def test_rename_missing_src_raises(self) -> None:
        with self.assertRaises(TaskError):
            run({"tasks": [{"action": "rename", "src": "none.txt", "name": "b.txt"}]}, self.base)

    def test_dry_run_does_not_touch_files(self) -> None:
        config = {
            "tasks": [
                {"action": "mkdir", "path": "out"},
                {"action": "copy", "src": "a.txt", "dst": "out/a.txt"},
                {"action": "rename", "src": "a.txt", "name": "b.txt"},
            ]
        }
        run(config, self.base, dry_run=True)
        self.assertFalse((self.base / "out").exists())
        self.assertTrue((self.base / "a.txt").exists())
        self.assertFalse((self.base / "b.txt").exists())

    def test_example_file_is_valid(self) -> None:
        # examples のサンプルが、ツールの書式チェックを通ることを確認（仕様変更時のサンプルの更新漏れ防止）
        examples = Path(__file__).resolve().parent.parent / "examples"
        self.assertTrue(validate_config(load_yaml(examples / "file_ops.yaml")))

    def test_base_dir_is_relative_to_given_dir(self) -> None:
        (self.base / "work").mkdir()
        run({"base_dir": "work", "tasks": [{"action": "mkdir", "path": "made"}]}, self.base)
        self.assertTrue((self.base / "work/made").is_dir())


if __name__ == "__main__":
    unittest.main()
