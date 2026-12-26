"""General manager only: branches and staff."""
from flask import Blueprint, jsonify
from sqlalchemy import func, select

from extensions import db
from models import Branch, Role, User
from schemas.admin import (
    UserCreateSchema, UserOutSchema, UserQuerySchema, UserUpdateSchema,
)
from utils.audit import log_action
from utils.decorators import current_user, roles_required
from utils.errors import ApiError
from utils.pagination import page_response
from utils.scope import get_in_org_or_404
from utils.validators import parse_body, parse_query

admin_bp = Blueprint("admin", __name__, url_prefix="/api")
GM = Role.GENERAL_MANAGER


def _ensure_email_free(email):
    taken = db.session.scalar(
        select(User.id).where(func.lower(User.email) == email.lower())
    )
    if taken:
        raise ApiError("A user with that email already exists.", 409)


# ---------- staff ----------

@admin_bp.get("/users")
@roles_required(GM)
def list_users():
    """
    List organization users
    ---
    tags:
      - Admin
    security:
      - Bearer: []
    parameters:
      - {name: role, in: query, type: string, required: false}
      - {name: branch_id, in: query, type: integer, required: false}
      - {name: page, in: query, type: integer, required: false, default: 1}
      - {name: per_page, in: query, type: integer, required: false, default: 20}
    responses:
      200:
        description: Paginated user list
      403:
        description: General manager role required
    """
    user = current_user()
    q = parse_query(UserQuerySchema())
    stmt = select(User).where(User.organization_id == user.organization_id).order_by(User.name)
    if "role" in q:
        stmt = stmt.where(User.role == q["role"])
    if "branch_id" in q:
        stmt = stmt.where(User.branch_id == q["branch_id"])
    return jsonify(page_response(stmt, UserOutSchema(), q["page"], q["per_page"]))


@admin_bp.post("/users")
@roles_required(GM)
def create_user():
    """
    Create a user
    ---
    tags:
      - Admin
    security:
      - Bearer: []
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required: [name, email, role, password]
          properties:
            name: {type: string}
            email: {type: string, format: email}
            role: {type: string}
            password: {type: string}
            phone: {type: string}
            branch_id: {type: integer}
    responses:
      201:
        description: User created
      409:
        description: Email already exists
      422:
        description: Invalid role or branch assignment
    """
    user = current_user()
    data = parse_body(UserCreateSchema())
    _ensure_email_free(data["email"])
    _validate_user_branch(user, data["role"], data.get("branch_id"))

    new_user = User(
        organization_id=user.organization_id,
        name=data["name"],
        username=_username_for_email(data["email"]),
        email=data["email"],
        phone=data.get("phone"),
        role=data["role"],
        branch_id=data.get("branch_id"),
    )
    new_user.set_password(data["password"])
    db.session.add(new_user)
    db.session.flush()
    log_action(user, "user_created", "user", new_user.id, after={"name": new_user.name}, branch_id=new_user.branch_id)
    db.session.commit()
    return jsonify(UserOutSchema().dump(new_user)), 201


@admin_bp.patch("/users/<int:user_id>")
@roles_required(GM)
def update_user(user_id):
    """
    Update a user
    ---
    tags:
      - Admin
    security:
      - Bearer: []
    parameters:
      - {name: user_id, in: path, type: integer, required: true}
      - name: body
        in: body
        required: true
        schema:
          type: object
          properties:
            name: {type: string}
            phone: {type: string}
            role: {type: string}
            branch_id: {type: integer}
            is_active: {type: boolean}
            password: {type: string}
    responses:
      200:
        description: User updated
      404:
        description: User not found
      422:
        description: Invalid role or branch assignment
    """
    actor = current_user()
    member = get_in_org_or_404(User, user_id, actor, "User")
    data = parse_body(UserUpdateSchema())
    role = data.get("role", member.role)
    branch_id = data.get("branch_id", member.branch_id)
    _validate_user_branch(actor, role, branch_id)

    before = {key: getattr(member, key) for key in data if key != "password"}
    for key in ("name", "phone", "role", "branch_id", "is_active"):
        if key in data:
            setattr(member, key, data[key])
    if "password" in data:
        member.set_password(data["password"])
        member.must_change_password = True

    log_action(
        actor,
        "user_updated",
        "user",
        member.id,
        before=before,
        after={key: getattr(member, key) for key in data if key != "password"},
        branch_id=member.branch_id,
    )
    db.session.commit()
    return jsonify(UserOutSchema().dump(member))


@admin_bp.post("/users/<int:user_id>/reset-totp")
@roles_required(GM)
def reset_user_totp(user_id):
    """
    Reset a user's TOTP authenticator
    ---
    tags:
      - Admin
    security:
      - Bearer: []
    parameters:
      - {name: user_id, in: path, type: integer, required: true}
    responses:
      200:
        description: TOTP secret cleared
      404:
        description: User not found
      403:
        description: General manager role required
    """
    actor = current_user()
    member = get_in_org_or_404(User, user_id, actor, "User")
    member.totp_secret = None
    log_action(actor, "totp_reset", "user", member.id, branch_id=member.branch_id)
    db.session.commit()
    return jsonify(UserOutSchema().dump(member))


def _validate_user_branch(actor, role, branch_id):
    if role == GM:
        if branch_id is not None:
            raise ApiError("General managers are not assigned to a branch.", 422)
        return
    if branch_id is None:
        raise ApiError("A branch is required for this role.", 422)

    branch = db.session.get(Branch, branch_id)
    if branch is None or branch.organization_id != actor.organization_id:
        raise ApiError("Branch not found.", 404)
    if not branch.is_active:
        raise ApiError("Users cannot be assigned to an inactive branch.", 422)


def _username_for_email(email):
    local_part = email.split("@", 1)[0].lower()
    base = "".join(char for char in local_part if char.isalnum() or char == "_") or "user"
    base = base[:30]
    username = base
    suffix = 1
    while db.session.scalar(select(User.id).where(User.username == username)) is not None:
        ending = str(suffix)
        username = f"{base[:30 - len(ending)]}{ending}"
        suffix += 1
    return username