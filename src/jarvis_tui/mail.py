import imaplib
import logging
import os
from pathlib import Path

from dotenv.main import load_dotenv
from email import policy
from email.parser import BytesParser
import re
import html


log = logging.getLogger("mail")
PROJECT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_DIR / ".env")
load_dotenv()

MAX_BODY_CHARS = 6000

def read_email(uid: str) -> str:
    """Lit le contenu d'un mail non lu par son UID, sans le marquer comme lu.
    Args:
        uid: Identifiant IMAP affiché par list_unread_emails.
    """
    if not uid.isdigit():
        return "Identifiant de mail invalide."
    log.info("[outil : read_email] uid=%s", uid)

    connection = _get_mail_connection()
    if connection is None:
        return "Boîte mail non configurée : renseignez MAIL_IMAP_* dans .env."

    with connection:
        raw = _fetch_part(connection, uid, "(BODY.PEEK[])")
        if not raw:
            return f"Mail {uid} introuvable ou vide."
        message = BytesParser(policy=policy.default).parsebytes(raw)

        return (
            f"Date : {message.get('Date', '(inconnu)')}\n"
            f"De : {message.get('From', '(inconnu)')}\n"
            f"Objet : {message.get('Subject', '(inconnu)')}\n\n"
            f"{_extract_body(message)}"
        )


def list_unread_emails(limit: int = 10) -> str:
    """Liste les mails non lus de la boîte IMAP (lecture seule, ne marque rien comme lu).
    Args:
        limit: Nombre maximal de mails à afficher.
    """
    log.info("[outil: list_unread_emails]")

    connection = _get_mail_connection()
    if connection is None:
        return "Boîte mail non configurée : renseignez MAIL_IMAP_* dans .env."

    with connection:
        status, response = connection.uid("SEARCH", None, "UNSEEN")  # type: ignore[arg-type]
        if not _is_ok(status):
            return "Impossible de rechercher les mails non lus."

        uids = response[0].decode().split()[: max(1, min(limit, 50))]
        lines = []
        for uid in uids:
            raw = _fetch_part(
                connection, uid, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])"
            )
            message = BytesParser(policy=policy.default).parsebytes(raw)
            lines.append(
                f"- UID {uid} | {message.get('Date', '(inconnu)')} | "
                f"{message.get('From', '(inconnu)')} | {message.get('Subject', '(inconnu)')}"
            )

    return "\n".join(lines) or "Aucun mail non lu."


def _is_ok(status) -> bool:
    text = status.decode(errors="replace") if isinstance(status, bytes) else str(status)
    return text.upper().startswith("OK")


def _get_mail_connection() -> imaplib.IMAP4_SSL | None:
    # check env
    host = os.getenv("MAIL_IMAP_HOST", "").strip()
    user = os.getenv("MAIL_IMAP_USER", "").strip()
    password = os.getenv("MAIL_IMAP_PASSWORD", "")
    if not (host and user and password):
        return None

    # create connection
    connection = imaplib.IMAP4_SSL(host, 993, timeout=15)
    try:
        connection.login(user, password)
        status, _ = connection.select("INBOX", readonly=True)
        if not _is_ok(status):
            raise RuntimeError("Ouverture en lecture seule impossible.")
        return connection
    except Exception:
        connection.logout()
        raise


def _fetch_part(connection, uid: str, item: str) -> bytes:
    """Extrait le contenu d'un BODY.PEEK[...] (réponse IMAP : BODY[...])."""
    status, data = connection.uid("FETCH", uid, item)
    if not _is_ok(status):
        return b""
    for part in data or []:
        if isinstance(part, tuple) and len(part) == 2:
            descriptor = (
                part[0].decode(errors="replace")
                if isinstance(part[0], bytes)
                else str(part[0])
            )
            if "BODY[" in descriptor:
                return part[1]
    return b""

def _extract_body(message) -> str:
    """Extrait le texte d'un message, en préférant text/plain à text/html."""
    plain: list[str] = []
    html_parts: list[str] = []
    for part in message.walk():
        if part.is_multipart() or part.get_content_disposition() == "attachment":
            continue
        content_type = part.get_content_type()
        if content_type not in {"text/plain", "text/html"}:
            continue
        try:
            text = part.get_content()
        except Exception:
            text = (part.get_payload(decode=True) or b"").decode(errors="replace")
        if isinstance(text, str) and text.strip():
            (plain if content_type == "text/plain" else html_parts).append(text.strip())

    if plain:
        body = "\n\n".join(plain)
    elif html_parts:
        raw = "\n".join(html_parts)
        raw = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", raw)
        raw = re.sub(r"(?i)<br\s*/?>|</(p|div|li|tr)>", "\n", raw)
        raw = re.sub(r"<[^>]+>", " ", raw)
        body = html.unescape(raw)
        body = "\n".join(line.strip() for line in body.splitlines()).strip()
        body = re.sub(r"\n{3,}", "\n\n", body)
    else:
        body = "(aucun corps texte)"

    return body[:MAX_BODY_CHARS]

MAIL_TOOLS = [list_unread_emails, read_email]
