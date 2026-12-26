from flask import Blueprint, jsonify
from sqlalchemy import func, select

from extensions import db
from models import Branch, Role
from schemas.branch import BranchCreateSchema, BranchOutSchema, BranchUpdateSchema
from utils.audit import log_action
from utils.decorators import current_user, roles_required
from utils.errors import ApiError
from utils.scope import get_in_org_or_404
from utils.validators import parse_body

branches_bp = Blueprint("branches", __name__, url_prefix="/api/branches")


@branches_bp.get("")
@roles_required(Role.GENERAL_MANAGER)
def list_branches():
    """
    List organization branches
    ---
    tags:
      - Branches
    security:
      - Bearer: []
    responses:
      200:
        description: Branch list
      403:
        description: General manager role required
    """
    user = current_user()
    branches = db.session.scalars(
        select(Branch)
        .where(Branch.organization_id == user.organization_id)
        .order_by(Branch.name)
    ).all()
    return jsonify(BranchOutSchema(many=True).dump(branches))


@branches_bp.post("")
@roles_required(Role.GENERAL_MANAGER)
def create_branch():
    """
    Create a branch
    ---
    tags:
      - Branches
    security:
      - Bearer: []
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required: [name]
          properties:
            name: {type: string}
            location: {type: string}
    responses:
      201:
        description: Branch created
      409:
        description: Branch name already exists
    """
    user = current_user()
    data = parse_body(BranchCreateSchema())
    _ensure_branch_name_free(user, data["name"])
    branch = Branch(
        organization_id=user.organization_id,
        name=data["name"],
        location=data.get("location"),
    )
    db.session.add(branch)
    db.session.flush()
    log_action(
        user,
        "branch_created",
        "branch",
        branch.id,
        after={"name": branch.name},
        branch_id=branch.id,
    )
    db.session.commit()
    return jsonify(BranchOutSchema().dump(branch)), 201


@branches_bp.patch("/<int:branch_id>")
@roles_required(Role.GENERAL_MANAGER)
def update_branch(branch_id):
    """
    Update a branch
    ---
    tags:
      - Branches
    security:
      - Bearer: []
    parameters:
      - {name: branch_id, in: path, type: integer, required: true}
      - name: body
        in: body
        required: true
        schema:
          type: object
          properties:
            name: {type: string}
            location: {type: string}
            is_active: {type: boolean}
    responses:
      200:
        description: Branch updated
      404:
        description: Branch not found
      409:
        description: Branch name already exists
    """
    user = current_user()
    branch = get_in_org_or_404(Branch, branch_id, user, "Branch")
    data = parse_body(BranchUpdateSchema())
    if "name" in data and data["name"] != branch.name:
        _ensure_branch_name_free(user, data["name"])

    before = {key: getattr(branch, key) for key in data}
    for key, value in data.items():
        setattr(branch, key, value)
    log_action(
        user,
        "branch_updated",
        "branch",
        branch.id,
        before=before,
        after=data,
        branch_id=branch.id,
    )
    db.session.commit()
    return jsonify(BranchOutSchema().dump(branch))


def _ensure_branch_name_free(user, name):
    taken = db.session.scalar(
        select(Branch.id).where(
            Branch.organization_id == user.organization_id,
            func.lower(Branch.name) == name.lower(),
        )
    )
    if taken:
        raise ApiError("A branch with that name already exists.", 409)