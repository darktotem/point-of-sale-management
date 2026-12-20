import secrets
from datetime import datetime, timedelta, timezone
from extensions import db, bcrypt


class Role:
    GENERAL_MANAGER = "general_manager"
    STORE_MANAGER = "store_manager"
    CASHIER = "cashier"
    SUPERVISOR = "supervisor"


ALL_ROLES = {
    Role.GENERAL_MANAGER, Role.STORE_MANAGER, Role.CASHIER, Role.SUPERVISOR
}
Role.ALL = ALL_ROLES

MAX_RECOVERY_ATTEMPTS = 5


def _utcnow_naive():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _matches(hashed, raw):
    try:
        return bcrypt.check_password_hash(hashed, raw)
    except ValueError: 
        return False


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey("organizations.id"), nullable=False, index=True)
    branch_id = db.Column(db.Integer, db.ForeignKey("branches.id"), nullable=True, index=True)
    branch_name = db.Column(db.String(120), nullable=True)
    name = db.Column(db.String(120), nullable=False)
    username = db.Column(db.String(30), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True)
    phone = db.Column(db.String(20))
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(30), nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    must_change_password = db.Column(db.Boolean, default=False, nullable=False)

    recovery_code_hash = db.Column(db.String(256))
    recovery_code_expires = db.Column(db.DateTime)
    recovery_attempts = db.Column(db.Integer, default=0, nullable=False)
    totp_secret = db.Column(db.String(32))

    created_at = db.Column(db.DateTime, default=_utcnow_naive)

    organization = db.relationship("Organization", back_populates="users")
    branch = db.relationship("Branch", back_populates="users")

    @property
    def sees_all_branches(self):
        return self.role == Role.GENERAL_MANAGER

    def set_password(self, raw):
        self.password_hash = bcrypt.generate_password_hash(raw).decode("utf-8")

    def check_password(self, raw):
        return _matches(self.password_hash, raw)

    def generate_recovery_code(self, hours=24):
        """Returns the plain code (shown once). Only the hash is stored."""
        code = "-".join(secrets.token_hex(2).upper() for _ in range(3))  # A1B2-C3D4-E5F6
        self.recovery_code_hash = bcrypt.generate_password_hash(code).decode("utf-8")
        self.recovery_code_expires = _utcnow_naive() + timedelta(hours=hours)
        self.recovery_attempts = 0
        return code

    def clear_recovery_code(self):
        self.recovery_code_hash = None
        self.recovery_code_expires = None
        self.recovery_attempts = 0

    def verify_recovery_code(self, code):
        if not self.recovery_code_hash or not self.recovery_code_expires:
            return False
        if self.recovery_code_expires < _utcnow_naive():
            return False
        if self.recovery_attempts >= MAX_RECOVERY_ATTEMPTS:
            return False
        if _matches(self.recovery_code_hash, (code or "").strip().upper()):
            return True
        self.recovery_attempts += 1
        return False

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "branch_name": self.branch_name,
            "username": self.username,
            "email": self.email,
            "role": self.role,
            "is_active": self.is_active,
            "must_change_password": self.must_change_password,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }