"""YAML に書かれた宛先（To / CC）・件名・本文で Outlook（クラシック）の新規メールを作成するツール。

メールは送信せず、作成画面を開くだけ（内容を確認してから手動で送信する）。
本文は Outlook の既定の署名の前に挿入する（YAML で signature: false にすると署名なし）。
本文は YAML の body に直接書くか、body_file でテキストファイルを指定する。
body_file と subject の {{名前}} は YAML の vars の値で置き換える（定義がなければエラー）。

使い方:
    .\\.venv\\Scripts\\python.exe -m toolkit.tools.outlook_mail examples/outlook_mail.yaml

YAML の書式は examples/outlook_mail.yaml を参照。
"""

import argparse
import re
from dataclasses import dataclass, field
from html import escape
from pathlib import Path
from typing import Any

from toolkit.core.cli import exit_on_error
from toolkit.core.io import load_text, load_yaml
from toolkit.core.logger import get_logger
from toolkit.core.paths import resolve_path

logger = get_logger(__name__)

# Outlook の OlItemType.olMailItem
OL_MAIL_ITEM = 0

# 置き換え用の文字 {{名前}}（名前は英数字・日本語・アンダースコア。{{ 名前 }} のように内側の空白も可）
PLACEHOLDER = re.compile(r"\{\{\s*(\w+)\s*\}\}")


class MailConfigError(Exception):
    """メール定義（YAML）の不備を表す例外。"""


class MailCreateError(Exception):
    """Outlook でのメール作成の失敗（pywin32 がない・Outlook を操作できない）を表す例外。"""


@dataclass
class MailDraft:
    """新規メールに設定する内容。"""

    to: list[str]
    subject: str
    body: str
    cc: list[str] = field(default_factory=list)
    signature: bool = True  # Outlook の既定の署名を本文の後ろに残すか


def _to_address_list(value: Any, key: str, errors: list[str]) -> list[str]:
    """宛先を文字列のリストに正規化する。単一の文字列、またはセミコロン区切りの文字列も受け付ける。"""
    if value is None:
        return []
    if isinstance(value, str):
        items = value.split(";")
    elif isinstance(value, list):
        items = value
    else:
        errors.append(f"'{key}' は文字列または文字列のリストで指定してください")
        return []

    addresses: list[str] = []
    for item in items:
        if not isinstance(item, str):
            errors.append(f"'{key}' に文字列以外の値が含まれています: {item!r}")
            continue
        if item.strip():
            addresses.append(item.strip())
    return addresses


def parse_config(config: Any, base_dir: Path = Path(".")) -> MailDraft:
    """設定を検証して MailDraft を返す。不備があれば全件まとめて MailConfigError を送出する。

    body_file の相対パスは base_dir を基準に解決する。
    """
    if not isinstance(config, dict):
        raise MailConfigError("YAMLのトップレベルはマッピング（key: value）である必要があります")

    errors: list[str] = []
    to = _to_address_list(config.get("to"), "to", errors)
    cc = _to_address_list(config.get("cc"), "cc", errors)
    if not to and not any("'to'" in e for e in errors):
        errors.append("'to' に1件以上の宛先を指定してください")

    subject = config.get("subject", "")
    if subject is None:
        subject = ""
    if not isinstance(subject, str):
        errors.append("'subject' は文字列で指定してください")

    signature = config.get("signature", True)
    if not isinstance(signature, bool):
        errors.append("'signature' は true / false で指定してください")

    variables = _parse_vars(config.get("vars"), errors)

    # 本文は body（固定文・置き換えなし）と body_file（テンプレート・置き換えあり）のどちらか一方
    body = ""
    body_file = config.get("body_file")
    if "body" in config and body_file is not None:
        errors.append("'body' と 'body_file' はどちらか一方だけを指定してください")
    elif body_file is not None:
        if not isinstance(body_file, str) or not body_file.strip():
            errors.append("'body_file' はファイルパスを文字列で指定してください")
        else:
            body = _render(load_text(resolve_path(body_file, base_dir)), variables, "body_file", errors)
    else:
        body = config.get("body", "")
        if body is None:
            body = ""
        if not isinstance(body, str):
            errors.append("'body' は文字列で指定してください")

    if isinstance(subject, str):
        subject = _render(subject, variables, "subject", errors)

    if errors:
        raise MailConfigError("メール定義に不備があります:\n  " + "\n  ".join(errors))
    return MailDraft(to=to, cc=cc, subject=subject, body=body, signature=signature)


def _parse_vars(value: Any, errors: list[str]) -> dict[str, str]:
    """vars（置き換え用の定義）を検証し、値を文字列に変換した dict を返す。"""
    if value is None:
        return {}
    if not isinstance(value, dict):
        errors.append("'vars' は「名前: 値」のマッピングで指定してください")
        return {}

    variables: dict[str, str] = {}
    for name, item in value.items():
        # 数値や日付（YAML が自動変換する）も文字列として扱う。null・リスト・マッピングは不可
        if item is None or isinstance(item, (list, dict)):
            errors.append(f"'vars' の '{name}' には文字列や数値などの単一の値を指定してください")
            continue
        variables[str(name)] = str(item)
    return variables


def _render(template: str, variables: dict[str, str], source: str, errors: list[str]) -> str:
    """テンプレート中の {{名前}} を vars の値で置き換える。vars に定義がない名前はエラーとして errors に追加する。"""
    missing = sorted({name for name in PLACEHOLDER.findall(template) if name not in variables})
    if missing:
        errors.append(f"'{source}' の置き換え用の文字に対応する 'vars' の定義がありません: {', '.join(missing)}")
        return template
    return PLACEHOLDER.sub(lambda m: variables[m.group(1)], template)


def create_mail(draft: MailDraft) -> None:
    """Outlook（クラシック）で新規メールを作成し、作成画面を表示する（送信はしない）。"""
    try:
        import win32com.client  # pywin32（Windows 専用のため実行時に読み込む）
    except ImportError as e:
        raise MailCreateError(
            "pywin32 が見つかりません。.\\.venv\\Scripts\\python.exe -m pip install -e . を実行してください"
        ) from e

    try:
        outlook = win32com.client.Dispatch("Outlook.Application")
        mail = outlook.CreateItem(OL_MAIL_ITEM)
        mail.To = "; ".join(draft.to)
        mail.CC = "; ".join(draft.cc)
        mail.Subject = draft.subject
        if not draft.signature:
            mail.Body = draft.body
        # 作成画面を表示した時点で、Outlook が既定の署名を本文に挿入する
        mail.Display()
        if draft.signature:
            _insert_body_before_signature(mail, draft.body)
    except Exception as e:  # COM のエラー（pywintypes.com_error など）をまとめて扱う
        raise MailCreateError(f"Outlook でのメール作成に失敗しました（クラシック版 Outlook が必要です）: {e}") from e

    logger.info("新規メールを作成しました: 件名=%s / To=%s / CC=%s", draft.subject, draft.to, draft.cc)


def _insert_body_before_signature(mail: Any, body: str) -> None:
    """署名が入った本文の先頭（署名の前）に本文を差し込む。"""
    if not body:
        return
    text = body.rstrip("\n") + "\n"
    try:
        # Word エディタ経由で先頭に挿入すると、Outlook の既定フォントがそのまま使われる（Word の段落区切りは \r）
        mail.GetInspector.WordEditor.Range(0, 0).InsertBefore(text.replace("\n", "\r"))
    except Exception as e:
        # Word エディタが使えない環境では HTML として先頭に差し込む
        logger.warning("Word エディタでの挿入に失敗したため HTML で挿入します: %s", e)
        mail.HTMLBody = insert_text_into_html(mail.HTMLBody, text)


def insert_text_into_html(html: str, text: str) -> str:
    """プレーンテキストを HTML エスケープし、<body> タグ直後（なければ先頭）に挿入した HTML を返す。"""
    lines = text.rstrip("\n").split("\n")
    fragment = "".join(f"<p>{escape(line) if line else '&nbsp;'}</p>" for line in lines) + "<p>&nbsp;</p>"
    match = re.search(r"<body[^>]*>", html, flags=re.IGNORECASE)
    if match is None:
        return fragment + html
    return html[: match.end()] + fragment + html[match.end() :]


def main() -> None:
    parser = argparse.ArgumentParser(
        description="YAMLの内容で Outlook（クラシック）の新規メールを作成する（送信はしない）"
    )
    parser.add_argument("config", type=Path, help="宛先・件名・本文を記述したYAMLファイル")
    args = parser.parse_args()

    with exit_on_error(logger, MailConfigError, MailCreateError):
        # body_file の相対パスの基準は YAML ファイルのあるフォルダ
        draft = parse_config(load_yaml(args.config), args.config.resolve().parent)
        create_mail(draft)


if __name__ == "__main__":
    main()
