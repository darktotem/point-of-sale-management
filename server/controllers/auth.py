from flask import Blueprint, current_app, jsonify
import jwt

from utils import totp
from extensions import db
from models import Role, User
from schemas.admin import UserOutSchema
from schemas.auth import (
    ChangePasswordSchema,
    LoginSchema,
    SetNewPasswordSchema,
    VerifyRecoveryCodeSchema,
)
from schemas.admin import UserOutSchema
from utils.audit import log_action
from utils.decorators import current_user, login_required, roles_required
from utils.errors import ApiError
from utils.security import create_reset_token, create_token, decode_reset_token
from utils.validators import parse_body

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.post("/login")
def login():
    """
    Log in
    ---
    tags:
      - Auth
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required: [email, password]
          properties:
            email: {type: string, format: email}
            password: {type: string}
    responses:
      200:
        description: Login successful, returns token and user
      401:
        description: Invalid credentials
      403:
        description: Account is inactive
    """
    data = parse_body(LoginSchema())
    user = User.query.filter_by(email=data["email"]).first()
    if not user or not user.check_password(data["password"]):
        return {"error": "Invalid username or password"}, 401
    if not user.is_active:
        return {"error": "Access denied. Contact GM"}, 403

    return {"token": create_token(user), "user": UserOutSchema().dump(user)}

@auth_bp.get("/me")
@login_required
def me():
    """
    Get the current authenticated user
    ---
    tags:
      - Auth
    security:
      - Bearer: []
    responses:
      200:
        description: Current user
      401:
        description: Authentication required
    """
    return jsonify(UserOutSchema().dump(current_user()))

@auth_bp.patch("/change_password")
@login_required
def change_password():
    """
    Change the current user's password
    ---
    tags:
      - Auth
    security:
      - Bearer: []
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required: [old_password, new_password, confirm_password]
          properties:
            old_password: {type: string}
            new_password: {type: string}
            confirm_password: {type: string}
    responses:
      200:
        description: Password updated and a new token returned
      400:
        description: Invalid or matching password values
      401:
        description: Authentication required
    """
    data = parse_body(ChangePasswordSchema())
    if data["new_password"] != data["confirm_password"]:
        raise ApiError("Passwords do not match", 400)

    user = current_user()
    if not user.check_password(data["old_password"]):
        raise ApiError("Current password is incorrect", 400)
    if data["new_password"] == data["old_password"]:
        raise ApiError("New password must be different", 400)

    user.set_password(data["new_password"])
    user.must_change_password = False
    user.clear_recovery_code()
    log_action(user, "change_password", "user", user.id)
    db.session.commit()
    return jsonify({
        "message": "Password updated",
        "token": create_token(user),
        "user": UserOutSchema().dump(user),
    })

@auth_bp.post("/totp/setup")
@roles_required(Role.SUPERVISOR, Role.GENERAL_MANAGER)
def totp_setup():
    """
    Set up TOTP authentication
    ---
    tags:
      - Auth
    security:
      - Bearer: []
    responses:
      201:
        description: Secret and authenticator provisioning URI returned
      409:
        description: Authenticator is already configured
      401:
        description: Authentication required
      403:
        description: Insufficient role
    """
    
    user = current_user()
    if user.totp_secret:
        raise ApiError("Authenticator already set up. Ask the general manager to reset it.", 409)

    user.totp_secret = totp.new_secret()
    db.session.commit()
    uri = totp.provisioning_uri(user.totp_secret, user.email, current_app.config["TOTP_ISSUER"])
    return jsonify(secret=user.totp_secret, otpauth_uri=uri), 201

@auth_bp.post("/verify_recovery_code")
def verify_recovery_code():
    """
    Verify a recovery code
    ---
    tags:
      - Auth
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required: [email, recovery_code]
          properties:
            email: {type: string, format: email}
            recovery_code: {type: string}
    responses:
      200:
        description: Recovery code accepted and reset token returned
      400:
        description: Invalid, expired, or inactive account
    """
    data = parse_body(VerifyRecoveryCodeSchema())
    generic = "Invalid or expired recovery code"
    user = User.query.filter_by(email=data["email"]).first()
    if not user or not user.is_active:
        raise ApiError(generic, 400)

    if not user.verify_recovery_code(data["recovery_code"]):
        db.session.commit()
        raise ApiError(generic, 400)

    user.clear_recovery_code()
    db.session.commit()
    return jsonify(reset_token=create_reset_token(user), expires_in_minutes=10)


@auth_bp.post("/set_new_password")
def set_new_password():
    """
    Set a new password using a recovery reset token
    ---
    tags:
      - Auth
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required: [reset_token, new_password, confirm_password]
          properties:
            reset_token: {type: string}
            new_password: {type: string}
            confirm_password: {type: string}
    responses:
      200:
        description: Password updated
      400:
        description: Invalid or expired reset session, or mismatched passwords
    """
    data = parse_body(SetNewPasswordSchema())
    if data["new_password"] != data["confirm_password"]:
        raise ApiError("Passwords do not match", 400)

    invalid = "Reset session is invalid. Ask IT for a new code"
    try:
        payload = decode_reset_token(data["reset_token"])
        user = db.session.get(User, int(payload["sub"]))
    except jwt.ExpiredSignatureError:
        raise ApiError("Reset session expired. Ask IT for a new code", 400)
    except (jwt.InvalidTokenError, ValueError, KeyError, TypeError):
        raise ApiError(invalid, 400)

    if not user or not user.is_active or payload.get("pwd") != user.password_hash[-12:]:
        raise ApiError(invalid, 400)

    user.set_password(data["new_password"])
    user.must_change_password = False
    user.clear_recovery_code()
    log_action(user, "recover_password", "user", user.id)
    db.session.commit()
    return jsonify(message="Password updated. You can now log in.")
