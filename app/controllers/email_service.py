import smtplib
from email.message import EmailMessage
from flask import current_app
from app.database import Database


class EmailService:
    """Sends email through any SMTP server you configure (free options: Gmail app password, Brevo, Mailtrap).
    Every message is also saved in email_outbox, so with no mail server set you can still read it (development)."""

    @classmethod
    def configured(cls):
        return bool(current_app.config.get("MAIL_SERVER"))

    @classmethod
    def send(cls, to_email, subject, body):
        """Returns True when a real email was sent."""
        sent = False
        if cls.configured():
            message = EmailMessage()
            message["From"], message["To"], message["Subject"] = current_app.config.get("MAIL_FROM", "ReclaimAI <no-reply@reclaimai.local>"), to_email, subject
            message.set_content(body)
            try:
                with smtplib.SMTP(current_app.config["MAIL_SERVER"], current_app.config.get("MAIL_PORT", 587), timeout=10) as smtp:
                    smtp.starttls()
                    if current_app.config.get("MAIL_USERNAME"):
                        smtp.login(current_app.config["MAIL_USERNAME"], current_app.config.get("MAIL_PASSWORD", ""))
                    smtp.send_message(message)
                sent = True
            except Exception:
                sent = False
        Database.execute("INSERT INTO email_outbox (to_email, subject, body, sent) VALUES (%s,%s,%s,%s)",
                         (to_email, subject[:200], body, 1 if sent else 0))
        return sent
