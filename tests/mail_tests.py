"""Tests du lecteur IMAP avec un serveur factice : contrat lecture seule."""
from email import policy
from email.parser import BytesParser
import imaplib

import jarvis_tui.mail as mail


# --- Fixtures : réponses IMAP factices --------------------------------------
# En-têtes seuls (pour BODY.PEEK[HEADER.FIELDS ...]), puis message complet
# (en-têtes + "\r\n\r\n" + corps) pour BODY.PEEK[].
SHORT_101 = (
    b"From: =?UTF-8?Q?Alice_Dupont?= <alice@example.com>\r\n"
    b"Subject: =?UTF-8?Q?R=C3=A9union_de_demain?=\r\n"
    b"Date: Mon, 21 Dec 2026 09:30:00 +0100\r\n\r\n"
)
FULL_101 = (
    b"From: =?UTF-8?Q?Alice_Dupont?= <alice@example.com>\r\n"
    b"Subject: =?UTF-8?Q?R=C3=A9union_de_demain?=\r\n"
    b"Date: Mon, 21 Dec 2026 09:30:00 +0100\r\n"
    b"MIME-Version: 1.0\r\n"
    b'Content-Type: multipart/alternative; boundary="sep"\r\n\r\n'
    b"--sep\r\nContent-Type: text/plain; charset=utf-8\r\n\r\n"
    b"Ordre du jour : budget et planning.\r\n"
    b"--sep\r\nContent-Type: text/html; charset=utf-8\r\n\r\n"
    b"<p>Ordre du jour : <b>budget</b> et planning.</p>\r\n"
    b"--sep--\r\n"
)
SHORT_102 = (
    b"From: Bob <bob@example.com>\r\n"
    b"Subject: Facture\r\n"
    b"Date: Mon, 21 Dec 2026 11:00:00 +0100\r\n\r\n"
)
FULL_102 = (
    b"From: Bob <bob@example.com>\r\n"
    b"Subject: Facture\r\n"
    b"Date: Mon, 21 Dec 2026 11:00:00 +0100\r\n"
    b"Content-Type: text/html; charset=utf-8\r\n\r\n"
    b"<style>body{color:red}</style><p>Montant : 42 &euro;</p><br><p>Merci.</p>\r\n"
)


class FakeIMAP:
    """Faux IMAP4_SSL : il mémorise les commandes au lieu de parler au réseau."""
    instances = []

    def __init__(self, host, port, timeout=None):
        self.calls = []
        FakeIMAP.instances.append(self)

    def __enter__(self):            # requis par `with connection:`
        self.calls.append(("__enter__",))
        return self

    def __exit__(self, *args):      # requis par `with connection:`
        self.calls.append(("__exit__",))
        self.logout()

    def login(self, user, password):
        self.calls.append(("login", user, password))
        return ("OK", [b"LOGIN completed"])

    def select(self, folder, readonly=False):
        self.calls.append(("select", folder, readonly))
        return ("OK", [b"2 EXISTS"])

    def uid(self, command, *args):
        self.calls.append(("uid", command, *args))
        if command == "SEARCH":
            return ("OK", [b"101 102"])
        if command == "FETCH":
            uid, item = args
            if uid == "101":
                raw = SHORT_101 if "HEADER.FIELDS" in item else FULL_101
            elif uid == "102":
                raw = SHORT_102 if "HEADER.FIELDS" in item else FULL_102
            else:
                return ("OK", [])          # _fetch_part -> b"" -> "introuvable"
            # Le serveur répond BODY[...] (jamais BODY.PEEK[...]).
            descriptor = f"{uid} (UID {uid} BODY[...])".encode()
            return ("OK", [(descriptor, raw)])
        raise AssertionError(f"Commande IMAP inattendue : {command}")

    def logout(self):
        self.calls.append(("logout",))


def _configure(monkeypatch):
    FakeIMAP.instances.clear()
    monkeypatch.setenv("MAIL_IMAP_HOST", "imap.example.com")
    monkeypatch.setenv("MAIL_IMAP_USER", "sylvain@example.com")
    monkeypatch.setenv("MAIL_IMAP_PASSWORD", "secret")
    monkeypatch.setattr(imaplib, "IMAP4_SSL", FakeIMAP)


# --- Couche 1 : configuration ------------------------------------------------
def test_not_configured(monkeypatch):
    for key in ("MAIL_IMAP_HOST", "MAIL_IMAP_USER", "MAIL_IMAP_PASSWORD"):
        monkeypatch.delenv(key, raising=False)
    assert "non configurée" in mail.list_unread_emails()
    assert "non configurée" in mail.read_email("101")
    assert FakeIMAP.instances == []      # aucune tentative de connexion


# --- Couche 2 : protocole / lecture seule ------------------------------------
def test_list_unread_emails_is_read_only(monkeypatch):
    _configure(monkeypatch)
    result = mail.list_unread_emails(limit=1)

    assert "Réunion de demain" in result   # RFC 2047 décodé
    assert "Alice Dupont" in result
    assert "Facture" not in result         # limit=1 respecté

    calls = FakeIMAP.instances[-1].calls
    assert ("select", "INBOX", True) in calls
    assert ("uid", "SEARCH", None, "UNSEEN") in calls
    assert ("uid", "FETCH", "101", "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])") in calls
    assert not any("STORE" in str(call) for call in calls)
    assert ("__exit__",) in calls and ("logout",) in calls


def test_read_email_peek_and_plain_text(monkeypatch):
    _configure(monkeypatch)
    result = mail.read_email("101")

    assert "Ordre du jour : budget et planning." in result
    assert "Réunion de demain" in result
    assert "<b>" not in result            # text/plain préféré au text/html

    calls = FakeIMAP.instances[-1].calls
    assert ("select", "INBOX", True) in calls
    assert ("uid", "FETCH", "101", "(BODY.PEEK[])") in calls
    assert not any("STORE" in str(call) for call in calls)


def test_read_email_missing_uid(monkeypatch):
    _configure(monkeypatch)
    assert "introuvable" in mail.read_email("999")


# --- Couche 3 : parsing du contenu -------------------------------------------
def test_read_email_html_fallback(monkeypatch):
    _configure(monkeypatch)
    result = mail.read_email("102")
    assert "Montant : 42 €" in result     # &euro; décodé
    assert "Merci." in result
    assert "<style>" not in result


def test_extract_body_ignores_attachments_and_truncates(monkeypatch):
    monkeypatch.setattr(mail, "MAX_BODY_CHARS", 40)
    raw = (
        b'Content-Type: multipart/mixed; boundary="sep"\r\n\r\n'
        b"--sep\r\nContent-Type: text/plain; charset=utf-8\r\n\r\n"
        + b"A" * 100 + b"\r\n"
        b"--sep\r\nContent-Type: text/plain; name='piece.txt'\r\n"
        b"Content-Disposition: attachment; filename='piece.txt'\r\n\r\n"
        b"SECRET JOINT\r\n--sep--\r\n"
    )
    message = BytesParser(policy=policy.default).parsebytes(raw)
    body = mail._extract_body(message)
    assert len(body) == 40
    assert "SECRET JOINT" not in body


# --- Garde-fou ---------------------------------------------------------------
def test_read_email_rejects_invalid_uid(monkeypatch):
    _configure(monkeypatch)
    assert "invalide" in mail.read_email("101; STORE 101 +FLAGS (\\Seen)")
    assert FakeIMAP.instances == []
