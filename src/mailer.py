"""Free live email via Gmail SMTP (or any SMTP). Used when SMS_LIVE is off."""
from __future__ import annotations

import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

logger = logging.getLogger("mailer")


def send_smtp_email(
    *,
    host: str,
    port: int,
    user: str,
    password: str,
    from_email: str,
    from_name: str,
    to_address: str,
    subject: str,
    body: str,
) -> dict:
    if not (user and password and to_address):
        return {"status": "error", "error": "email_not_configured"}
    msg = MIMEMultipart("alternative")
    msg["From"] = f"{from_name} <{from_email}>"
    msg["To"] = to_address
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain"))
    with smtplib.SMTP(host, port, timeout=30) as srv:
        srv.starttls()
        srv.login(user, password)
        srv.sendmail(from_email, [to_address], msg.as_string())
    logger.info("Email sent to %s (%s)", to_address, subject)
    return {"status": "sent", "channel": "email", "to": to_address}
