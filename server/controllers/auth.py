from flask import Blueprint, current_app, jsonify
from server.utils import totp
from sqlalchemy import func, select

from extensions import db
from models import Role, User
from schemas.admin import UserOutSchema
from schemas.auth import LoginSchema
from utils.decorators import current_user, login_required, roles_required
from utils.errors import ApiError
from utils.security import create_token
from utils.validators import parse_body

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@bp.post("/login")
def login():
    data = parse_body(LoginSchema())
    user = db.session.scalar(select(User).where(func.lower(User.email) == data["email"].lower()))
    if user is None or not user.is_active or not user.check_password(data["password"]):
        raise ApiError("Invalid email or password.", 401)
    return jsonify(token=create_token(user), user=UserOutSchema().dump(user))


@bp.get("/me")
@login_required
def me():
    return jsonify(UserOutSchema().dump(current_user()))


@bp.post("/totp/setup")
@roles_required(Role.SUPERVISOR, Role.GENERAL_MANAGER)
def totp_setup():
    """One-time: creates the secret and returns the link for an authenticator app.
    Shown once. To redo it, the general manager resets it (POST /api/users/<id>/reset-totp)."""
    
    user = current_user()
    if user.totp_secret:
        raise ApiError("Authenticator already set up. Ask the general manager to reset it.", 409)

    user.totp_secret = totp.new_secret()
    db.session.commit()
    uri = totp.provisioning_uri(user.totp_secret, user.email, current_app.config["TOTP_ISSUER"])
    return jsonify(secret=user.totp_secret, otpauth_uri=uri), 201