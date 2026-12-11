import logging
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from toolkit.tools.outlook_mail import (
    MailConfigError,
    MailCreateError,
    MailDraft,
    create_mail,
    insert_text_into_html,
    parse_config,
)


def setUpModule() -> None:
    # テスト中はツールの INFO / WARNING ログを出さない（テスト結果を読みやすくするため）
    logging.disable(logging.WARNING)


def tearDownModule() -> None:
    logging.disable(logging.NOTSET)


class TestParseConfig(unittest.TestCase):
    def test_list_addresses(self) -> None:
        draft = parse_config(
            {
                "to": ["a@example.com", "b@example.com"],
                "cc": ["c@example.com"],
                "subject": "件名",
                "body": "本文\n2行目",
            }
        )
        self.assertEqual(
            draft,
            MailDraft(to=["a@example.com", "b@example.com"], cc=["c@example.com"], subject="件名", body="本文\n2行目"),
        )

    def test_semicolon_string_addresses(self) -> None:
        # セミコロン区切りの文字列も分割され、前後の空白と空要素は除去される
        draft = parse_config({"to": "a@example.com; b@example.com;", "subject": "s", "body": "b"})
        self.assertEqual(draft.to, ["a@example.com", "b@example.com"])

    def test_cc_subject_body_optional(self) -> None:
        draft = parse_config({"to": "a@example.com"})
        self.assertEqual(draft.cc, [])
        self.assertEqual(draft.subject, "")
        self.assertEqual(draft.body, "")

    def test_missing_to_raises(self) -> None:
        with self.assertRaises(MailConfigError):
            parse_config({"subject": "s", "body": "b"})

    def test_not_mapping_raises(self) -> None:
        with self.assertRaises(MailConfigError):
            parse_config(["a@example.com"])

    def test_invalid_types_reported_together(self) -> None:
        # 複数の不備はまとめて報告される
        with self.assertRaises(MailConfigError) as cm:
            parse_config({"to": 123, "cc": ["ok@example.com", 1], "subject": 1, "body": ["x"]})
        message = str(cm.exception)
        for key in ("'to'", "'cc'", "'subject'", "'body'"):
            self.assertIn(key, message)

    def test_signature_default_true(self) -> None:
        self.assertTrue(parse_config({"to": "a@example.com"}).signature)

    def test_signature_false(self) -> None:
        self.assertFalse(parse_config({"to": "a@example.com", "signature": False}).signature)

    def test_signature_invalid_type_raises(self) -> None:
        with self.assertRaises(MailConfigError):
            parse_config({"to": "a@example.com", "signature": "yes"})


class TestBodyFile(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.base_dir = Path(self._tmpdir.name)

    def tearDown(self) -> None:
        self._tmpdir.cleanup()

    def _write_template(self, text: str, name: str = "body.txt") -> str:
        (self.base_dir / name).write_text(text, encoding="utf-8")
        return name

    def test_placeholders_replaced_in_body_and_subject(self) -> None:
        name = self._write_template("{{宛名}}様\n{{ date }}に開催します。\n")
        draft = parse_config(
            {
                "to": "a@example.com",
                "subject": "{{date}} のご案内",
                "body_file": name,
                "vars": {"宛名": "山田", "date": "12/15"},
            },
            self.base_dir,
        )
        self.assertEqual(draft.subject, "12/15 のご案内")
        self.assertEqual(draft.body, "山田様\n12/15に開催します。\n")

    def test_non_string_values_converted(self) -> None:
        # YAML が数値として読んだ値も文字列として置き換わる
        name = self._write_template("{{count}}件")
        draft = parse_config({"to": "a@example.com", "body_file": name, "vars": {"count": 3}}, self.base_dir)
        self.assertEqual(draft.body, "3件")

    def test_unused_vars_ok(self) -> None:
        # vars に定義があってもテンプレートで使われていなければ、そのまま続行する
        name = self._write_template("固定文")
        draft = parse_config({"to": "a@example.com", "body_file": name, "vars": {"unused": "x"}}, self.base_dir)
        self.assertEqual(draft.body, "固定文")

    def test_undefined_placeholders_reported_together(self) -> None:
        # body_file と subject の未定義の名前がまとめて報告される
        name = self._write_template("{{a}} {{b}} {{defined}}")
        with self.assertRaises(MailConfigError) as cm:
            parse_config(
                {"to": "a@example.com", "subject": "{{c}}", "body_file": name, "vars": {"defined": "x"}},
                self.base_dir,
            )
        message = str(cm.exception)
        self.assertIn("'body_file' の置き換え用の文字に対応する 'vars' の定義がありません: a, b", message)
        self.assertIn("'subject' の置き換え用の文字に対応する 'vars' の定義がありません: c", message)

    def test_inline_body_not_replaced(self) -> None:
        # body（固定文）は置き換えの対象外
        draft = parse_config({"to": "a@example.com", "body": "{{name}}様"})
        self.assertEqual(draft.body, "{{name}}様")

    def test_body_and_body_file_both_raises(self) -> None:
        name = self._write_template("本文")
        with self.assertRaises(MailConfigError):
            parse_config({"to": "a@example.com", "body": "本文", "body_file": name}, self.base_dir)

    def test_missing_body_file_raises_file_not_found(self) -> None:
        with self.assertRaises(FileNotFoundError):
            parse_config({"to": "a@example.com", "body_file": "not_found.txt"}, self.base_dir)

    def test_invalid_vars_raises(self) -> None:
        name = self._write_template("本文")
        for vars_value in (["a"], {"a": None}, {"a": [1, 2]}):
            with self.subTest(vars=vars_value):
                with self.assertRaises(MailConfigError):
                    parse_config({"to": "a@example.com", "body_file": name, "vars": vars_value}, self.base_dir)


class TestExampleFiles(unittest.TestCase):
    def test_template_example_renders(self) -> None:
        # examples のテンプレートサンプルが、未定義の名前なく展開できることを確認
        from toolkit.core.io import load_yaml

        examples = Path(__file__).resolve().parent.parent / "examples"
        draft = parse_config(load_yaml(examples / "outlook_mail_template.yaml"), examples)
        self.assertNotIn("{{", draft.subject + draft.body)
        self.assertIn("山田様", draft.body)


class TestCreateMail(unittest.TestCase):
    """Outlook を起動せず、win32com を偽物（モック）に差し替えて create_mail の動きを確認する。"""

    def setUp(self) -> None:
        self.win32com = mock.MagicMock()
        self.mail = self.win32com.client.Dispatch.return_value.CreateItem.return_value
        patcher = mock.patch.dict("sys.modules", {"win32com": self.win32com, "win32com.client": self.win32com.client})
        patcher.start()
        self.addCleanup(patcher.stop)

    def _draft(self, signature: bool) -> MailDraft:
        return MailDraft(
            to=["a@example.com", "b@example.com"], cc=[], subject="件名", body="1行目\n2行目\n", signature=signature
        )

    def test_with_signature_inserts_body_before_signature(self) -> None:
        create_mail(self._draft(signature=True))
        self.assertEqual(self.mail.To, "a@example.com; b@example.com")
        self.assertEqual(self.mail.Subject, "件名")
        self.mail.Display.assert_called_once()
        # 署名が入った後に、Word エディタで先頭へ本文を挿入する（改行は Word の段落区切り \r）
        self.mail.GetInspector.WordEditor.Range.return_value.InsertBefore.assert_called_once_with("1行目\r2行目\r")

    def test_without_signature_sets_body_directly(self) -> None:
        create_mail(self._draft(signature=False))
        self.assertEqual(self.mail.Body, "1行目\n2行目\n")
        self.mail.GetInspector.WordEditor.Range.assert_not_called()

    def test_outlook_failure_raises_mail_create_error(self) -> None:
        self.win32com.client.Dispatch.side_effect = RuntimeError("COM error")
        with self.assertRaises(MailCreateError):
            create_mail(self._draft(signature=True))


class TestInsertTextIntoHtml(unittest.TestCase):
    def test_inserted_after_body_tag_before_signature(self) -> None:
        html = '<html><head></head><body lang="JA"><div>署名</div></body></html>'
        result = insert_text_into_html(html, "1行目\n\n<3行目>\n")
        self.assertEqual(
            result,
            '<html><head></head><body lang="JA">'
            "<p>1行目</p><p>&nbsp;</p><p>&lt;3行目&gt;</p><p>&nbsp;</p>"
            "<div>署名</div></body></html>",
        )

    def test_no_body_tag_prepends(self) -> None:
        self.assertEqual(insert_text_into_html("<div>署名</div>", "本文"), "<p>本文</p><p>&nbsp;</p><div>署名</div>")


if __name__ == "__main__":
    unittest.main()
