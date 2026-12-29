import logging
import smtplib
from email.message import EmailMessage

from .config import get_settings

log = logging.getLogger("mailer")
# Captured in non-SMTP mode so tests and local development can read verification links.
outbox: list[dict] = []


def send_mail(to: str, subject: str, body: str) -> None:
    s = get_settings()
    if not s.smtp_host:
        outbox.append({"to": to, "subject": subject, "body": body})
        if s.env != "production":
            log.info("MAIL to=%s subject=%s\n%s", to, subject, body)
        return
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = s.mail_from, to, subject
    msg.set_content(body)
    try:
        with smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=10) as smtp:
            smtp.starttls()
            if s.smtp_user:
                smtp.login(s.smtp_user, s.smtp_password)
            smtp.send_message(msg)
    except Exception:  # mail failure must never break the request
        log.exception("Failed to send mail to %s", to)
