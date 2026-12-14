from datetime import datetime, timedelta, timezone

import jwt
from flask import current_app, g, request

from extensions import db
from models import User
from utils.errors import ApiError


def create_token(user):
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user.id),
        "role": user.role,
        "iat": now,
        "exp": now + timedelta(hours=current_app.config["JWT_EXPIRES_HOURS"]),
    }
    return jwt.encode(payload, current_app.config["SECRET_KEY"], algorithm="HS256")


def load_current_user():
    """Read the Bearer token, load the user, cache it on flask.g."""
    if getattr(g, "current_user", None) is not None:
        return g.current_user

    header = request.headers.get("Authorization", "")
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise ApiError("Missing or invalid Authorization header.", 401)

    try:
        payload = jwt.decode(token, current_app.config["SECRET_KEY"], algorithms=["HS256"])
        user_id = int(payload["sub"])
    except jwt.ExpiredSignatureError:
        raise ApiError("Session expired. Please log in again.", 401)
    except (jwt.InvalidTokenError, KeyError, ValueError):
        raise ApiError("Invalid token.", 401)

    user = db.session.get(User, user_id)
    if user is None or not user.is_active:
        raise ApiError("Account not found or deactivated.", 401)

    g.current_user = user
    return user