from werkzeug.security import generate_password_hash, check_password_hash
from app.database import Database
from app.models.base_model import BaseModel


class UserModel(BaseModel):
    table = "users"
    columns = ("name", "email", "phone", "password_hash", "role", "failed_verifications")

    ROLES = ("user", "finder", "staff", "admin")

    @classmethod
    def register(cls, name, email, password, phone=None, role="user"):
        """Create an account with a hashed password. Returns the new user id."""
        if role not in cls.ROLES:
            role = "user"
        return cls.create(name=name, email=email.lower(), phone=phone or None,
                          password_hash=generate_password_hash(password), role=role)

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
