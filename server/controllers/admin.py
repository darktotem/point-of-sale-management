"""General manager only: branches and staff."""
from flask import Blueprint, jsonify
from sqlalchemy import func, select

from extensions import db
from models import Branch, Role, User
from schemas.admin import (
    BranchCreateSchema, BranchOutSchema, BranchUpdateSchema, UserCreateSchema,
    UserOutSchema, UserQuerySchema,
)
from utils.audit import log_action
from utils.decorators import current_user, roles_required
from utils.errors import ApiError
from utils.pagination import page_response
from utils.scope import get_in_org_or_404
from utils.validators import parse_body, parse_query

admin_bp = Blueprint("admin", __name__, url_prefix="/api")
GM = Role.GENERAL_MANAGER


# ---------- branches ----------

@admin_bp.get("/branches")
@roles_required(GM)
def list_branches():
    user = current_user()
    branches = db.session.scalars(
        select(Branch).where(Branch.organization_id == user.organization_id).order_by(Branch.name)
    ).all()
    return jsonify(BranchOutSchema(many=True).dump(branches))


@admin_bp.post("/branches")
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


@admin_bp.patch("/branches/<int:branch_id>")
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
    user = current_user()
    data = parse_body(UserCreateSchema())
    _ensure_email_free(data["email"])

    new_user = User(
        organization_id=user.organization_id,
        name=data["name"],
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