import hashlib
import hmac
import secrets
from datetime import datetime, timedelta
from flask import current_app
from app.controllers.email_service import EmailService
from app.database import Database


class OtpService:
    """6-digit one-time codes for email verification and password reset. Codes are stored hashed, expire after
    10 minutes, are single-use and are locked after 5 wrong tries."""

    LIFETIME_MINUTES = 10
    MAX_ATTEMPTS = 5
    SUBJECTS = {"verify": "Your ReclaimAI verification code", "reset": "Your ReclaimAI password reset code"}
    PURPOSE_TEXT = {"verify": "verify your email address", "reset": "reset your password"}

    @staticmethod
    def _hash(user_id, purpose, code):
        secret = current_app.config["SECRET_KEY"].encode()
        return hmac.new(secret, f"{user_id}:{purpose}:{code}".encode(), hashlib.sha256).hexdigest()

    @classmethod
    def issue(cls, user, purpose):
        """Creates a fresh code (older ones stop working) and emails it. Returns (code, really_emailed)."""
        Database.execute("UPDATE otp_codes SET used = 1 WHERE user_id = %s AND purpose = %s AND used = 0", (user["id"], purpose))
        code = f"{secrets.randbelow(10 ** 6):06d}"
        Database.execute("INSERT INTO otp_codes (user_id, purpose, code_hash, expires_at) VALUES (%s,%s,%s,%s)",
                         (user["id"], purpose, cls._hash(user["id"], purpose, code),
                          datetime.now() + timedelta(minutes=cls.LIFETIME_MINUTES)))
        emailed = EmailService.send(
            user["email"], cls.SUBJECTS[purpose],
            f"Hello {user['name']},\n\nUse this code to {cls.PURPOSE_TEXT[purpose]}: {code}\n\n"
            f"It works for {cls.LIFETIME_MINUTES} minutes. If you did not ask for it, ignore this email.\n\nReclaimAI")
        return code, emailed

    @classmethod
    def check(cls, user_id, purpose, code):
        """Returns (ok, message)."""
        row = Database.fetch_one("SELECT * FROM otp_codes WHERE user_id = %s AND purpose = %s AND used = 0 "
                                 "ORDER BY id DESC LIMIT 1", (user_id, purpose))
        if not row or row["expires_at"] < datetime.now():
            return False, "That code has expired. Ask for a new one."
        if row["attempts"] >= cls.MAX_ATTEMPTS:
            return False, "Too many wrong tries. Ask for a new code."
        Database.execute("UPDATE otp_codes SET attempts = attempts + 1 WHERE id = %s", (row["id"],))
        if not hmac.compare_digest(row["code_hash"], cls._hash(user_id, purpose, (code or "").strip())):
            return False, "That code is not correct."
        Database.execute("UPDATE otp_codes SET used = 1 WHERE id = %s", (row["id"],))
        return True, "OK"
