from werkzeug.security import generate_password_hash, check_password_hash
from app.database import Database
from app.models.base_model import BaseModel


class UserModel(BaseModel):
    table = "users"
    columns = ("name", "email", "phone", "password_hash", "role", "failed_verifications", "status", "trust_score", "email_verified")

    ROLES = ("user", "finder", "staff", "admin")

    @classmethod
    def register(cls, name, email, password, phone=None, role="user", verified=True):
        """Create an account with a hashed password. Returns the new user id."""
        if role not in cls.ROLES:
            role = "user"
        return cls.create(name=name, email=email.lower(), phone=phone or None,
                          password_hash=generate_password_hash(password), role=role,
                          email_verified=1 if verified else 0)

    @classmethod
    def find_by_email(cls, email):
        return cls.find_by(email=email.lower())

    @classmethod
    def find_by_login(cls, identifier):
        """The login box accepts either an email or a phone number."""
        return Database.fetch_one("SELECT * FROM users WHERE email = %s OR phone = %s LIMIT 1",
                                  (identifier.lower(), identifier))

    @classmethod
    def authenticate(cls, identifier, password):
        user = cls.find_by_login(identifier)
        if user and check_password_hash(user["password_hash"], password):
            return user
        return None

    @classmethod
    def set_role(cls, user_id, role):
        if role in cls.ROLES:
            cls.update(user_id, role=role)

    @classmethod
    def add_failed_verification(cls, user_id):
        Database.execute("UPDATE users SET failed_verifications = failed_verifications + 1 WHERE id = %s", (user_id,))

    @classmethod
    def all_users(cls):
        return Database.fetch_all("SELECT id, name, email, phone, role, status, failed_verifications FROM users ORDER BY id")

    @classmethod
    def users_by_id(cls):
        return {user["id"]: user for user in cls.all_users()}

    @classmethod
    def set_status(cls, user_id, status):
        if status in ("active", "suspended"):
            cls.update(user_id, status=status)

    @classmethod
    def set_password(cls, user_id, password):
        cls.update(user_id, password_hash=generate_password_hash(password))

    @classmethod
    def check_password(cls, user, password):
        return check_password_hash(user["password_hash"], password)

    @classmethod
    def phone_taken(cls, phone, except_user_id):
        return Database.fetch_one("SELECT id FROM users WHERE phone = %s AND id <> %s", (phone, except_user_id)) is not None
    