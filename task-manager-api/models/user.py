import hashlib
from werkzeug.security import generate_password_hash, check_password_hash
from database import db
from utils.helpers import utc_now, format_date


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default="user")
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utc_now)

    def to_dict(self) -> dict:
        """Serializes User entity excluding the sensitive password hash."""
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "role": self.role,
            "active": self.active,
            "created_at": format_date(self.created_at),
        }

    def set_password(self, pwd: str) -> None:
        self.password = generate_password_hash(pwd)

    def check_password(self, pwd: str) -> bool:
        if not self.password:
            return False
        if self.password.startswith(("scrypt:", "pbkdf2:")):
            return check_password_hash(self.password, pwd)
        # Fallback for legacy MD5 rows if an existing database file is reused without re-seeding
        legacy_md5 = hashlib.md5(pwd.encode()).hexdigest()
        return self.password == legacy_md5

    def is_admin(self) -> bool:
        return self.role == "admin"
