import unittest

from toolkit.tools.outlook_mail import MailConfigError, MailDraft, insert_text_into_html, parse_config


class TestParseConfig(unittest.TestCase):
    def test_list_addresses(self) -> None:
        draft = parse_config(
            {"to": ["a@example.com", "b@example.com"], "cc": ["c@example.com"], "subject": "件名", "body": "本文\n2行目"}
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
