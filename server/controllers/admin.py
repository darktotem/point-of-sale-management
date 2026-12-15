"""General manager only: branches and staff."""
from flask import Blueprint, jsonify
from sqlalchemy import func, select

from extensions import db
from models import Branch, Role, User
from schemas.admin import (
    BranchCreateSchema, BranchOutSchema, BranchUpdateSchema, UserCreateSchema,
    UserOutSchema, UserQuerySchema, UserUpdateSchema,
)
from utils.audit import log_action
from utils.decorators import current_user, roles_required
from utils.errors import ApiError
from utils.pagination import page_response
from utils.scope import get_in_org_or_404
from utils.validators import parse_body, parse_query

bp = Blueprint("admin", __name__, url_prefix="/api")
GM = Role.GENERAL_MANAGER


# ---------- branches ----------

@bp.get("/branches")
@roles_required(GM)
def list_branches():
    user = current_user()
    branches = db.session.scalars(
        select(Branch).where(Branch.organization_id == user.organization_id).order_by(Branch.name)
    ).all()
    return jsonify(BranchOutSchema(many=True).dump(branches))


@bp.post("/branches")
@roles_required(GM)
def create_branch():
    user = current_user()
    data = parse_body(BranchCreateSchema())
    _ensure_branch_name_free(user, data["name"])

    branch = Branch(organization_id=user.organization_id, name=data["name"], location=data.get("location"))
    db.session.add(branch)
    db.session.flush()
    log_action(user, "branch_created", "branch", branch.id, after={"name": branch.name}, branch_id=branch.id)
    db.session.commit()
    return jsonify(BranchOutSchema().dump(branch)), 201


@bp.patch("/branches/<int:branch_id>")
@roles_required(GM)
def update_branch(branch_id):
    user = current_user()
    branch = get_in_org_or_404(Branch, branch_id, user, "Branch")
    data = parse_body(BranchUpdateSchema())

    if "name" in data and data["name"] != branch.name:
        _ensure_branch_name_free(user, data["name"])

    before = {k: getattr(branch, k) for k in data}
    for key, value in data.items():
        setattr(branch, key, value)
    log_action(user, "branch_updated", "branch", branch.id, before=before, after=data, branch_id=branch.id)
    db.session.commit()
    return jsonify(BranchOutSchema().dump(branch))


def _ensure_branch_name_free(user, name):
    taken = db.session.scalar(
        select(Branch.id).where(Branch.organization_id == user.organization_id, func.lower(Branch.name) == name.lower())
    )
    if taken:
        raise ApiError("A branch with that name already exists.", 409)


# ---------- staff ----------

@bp.get("/users")
@roles_required(GM)
def list_users():
    user = current_user()
    q = parse_query(UserQuerySchema())
    stmt = select(User).where(User.organization_id == user.organization_id).order_by(User.name)
    if "role" in q:
        stmt = stmt.where(User.role == q["role"])
    if "branch_id" in q:
        stmt = stmt.where(User.branch_id == q["branch_id"])
    return jsonify(page_response(stmt, UserOutSchema(), q["page"], q["per_page"]))


@bp.post("/users")
@roles_required(GM)
def create_user():
    actor = current_user()
    data = parse_body(UserCreateSchema())
    email = data["email"].lower()

    if db.session.scalar(select(User.id).where(func.lower(User.email) == email)):
        raise ApiError("A user with that email already exists.", 409)

    branch_id = _validated_branch_for_role(actor, data["role"], data.get("branch_id"))

    new_user = User(
        organization_id=actor.organization_id, branch_id=branch_id, name=data["name"],
        email=email, phone=data.get("phone"), role=data["role"],
    )
    new_user.set_password(data["password"])
    db.session.add(new_user)
    db.session.flush()
    log_action(actor, "user_created", "user", new_user.id,
               after={"email": email, "role": new_user.role, "branch_id": branch_id}, branch_id=branch_id)
    db.session.commit()
    return jsonify(UserOutSchema().dump(new_user)), 201


@bp.patch("/users/<int:user_id>")
@roles_required(GM)
def update_user(user_id):
    actor = current_user()
    target = get_in_org_or_404(User, user_id, actor, "User")
    data = parse_body(UserUpdateSchema())

    if target.id == actor.id and (data.get("is_active") is False or ("role" in data and data["role"] != target.role)):
        raise ApiError("You cannot deactivate yourself or change your own role.", 409)

    if "role" in data or "branch_id" in data:
        role = data.get("role", target.role)
        requested_branch = data["branch_id"] if "branch_id" in data else target.branch_id
        data["branch_id"] = _validated_branch_for_role(actor, role, requested_branch)

    before = {"role": target.role, "branch_id": target.branch_id, "is_active": target.is_active}
    password = data.pop("password", None)
    for key, value in data.items():
        setattr(target, key, value)
    if password:
        target.set_password(password)

    after = {"role": target.role, "branch_id": target.branch_id, "is_active": target.is_active}
    if before != after or password:
        log_action(actor, "user_updated", "user", target.id, before=before,
                   after={**after, "password_changed": bool(password)}, branch_id=target.branch_id)
    db.session.commit()
    return jsonify(UserOutSchema().dump(target))


@bp.post("/users/<int:user_id>/reset-totp")
@roles_required(GM)
def reset_totp(user_id):
    actor = current_user()
    target = get_in_org_or_404(User, user_id, actor, "User")
    target.totp_secret = None
    log_action(actor, "totp_reset", "user", target.id, branch_id=target.branch_id)
    db.session.commit()
    return jsonify(UserOutSchema().dump(target))


def _validated_branch_for_role(actor, role, branch_id):
    """General managers have no branch (all branches). Everyone else needs one."""
    if role == Role.GENERAL_MANAGER:
        return None
    if branch_id is None:
        raise ApiError("branch_id is required for this role.", 422)
    branch = get_in_org_or_404(Branch, branch_id, actor, "Branch")
    return branch.id
