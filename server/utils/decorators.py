from functools import wraps

from flask import g

from utils.errors import ApiError
from utils.security import load_current_user


def current_user():
    return g.current_user


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        load_current_user()
        return fn(*args, **kwargs)

    return wrapper


def roles_required(*roles):
    """Allow only the listed roles. Also requires a valid login."""

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = load_current_user()
            if user.role not in roles:
                raise ApiError("You do not have permission to do this.", 403)
            return fn(*args, **kwargs)

        return wrapper

    return decorator