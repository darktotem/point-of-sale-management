from operator import and_, or_

from flask import Blueprint, jsonify
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from extensions import db
from models import ApprovalMethod, Branch, Role, Sale, User, VoidRequest
from schemas.void import VoidCreateSchema, VoidOutSchema, VoidQuerySchema, VoidTotpSchema
from services import sale_service
from utils import totp
from utils.decorators import current_user, roles_required
from utils.errors import ApiError
from utils.pagination import page_response
from utils.scope import resolve_branch_id
from utils.validators import parse_body, parse_query
from controllers.sales import _get_sale

void_bp = Blueprint("voids", __name__, url_prefix="/api")
APPROVERS = (Role.SUPERVISOR, Role.GENERAL_MANAGER)


@void_bp.post("/sales/<int:sale_id>/void-requests")
@roles_required(Role.CASHIER, Role.SUPERVISOR)
def request_void(sale_id):
    """
    Request a sale void
    ---
    tags:
      - Voids
    security:
      - Bearer: []
    parameters:
      - {name: sale_id, in: path, type: integer, required: true}
      - name: body
        in: body
        required: true
        schema:
          type: object
          required: [reason]
          properties:
            reason: {type: string}
    responses:
      201:
        description: Void request created
      404:
        description: Sale not found
    """
    user = current_user()
    sale = _get_sale(user, sale_id)
    data = parse_body(VoidCreateSchema())
    void_request = sale_service.request_void(user, sale, data["reason"])
    return jsonify(VoidOutSchema().dump(void_request)), 201


@void_bp.get("/void-requests")
@roles_required(*APPROVERS)
def list_void_requests():
    """
    List void requests
    ---
    tags:
      - Voids
    security:
      - Bearer: []
    parameters:
      - {name: branch_id, in: query, type: integer, required: false}
      - {name: status, in: query, type: string, required: false}
      - {name: page, in: query, type: integer, required: false, default: 1}
      - {name: per_page, in: query, type: integer, required: false, default: 20}
    responses:
      200:
        description: Paginated void requests
    """
    user = current_user()
    q = parse_query(VoidQuerySchema())
    branch_id = resolve_branch_id(user, q.get("branch_id"))
    stmt = (
        select(VoidRequest)
        .join(Sale, Sale.id == VoidRequest.sale_id)
        .join(Branch, Branch.id == Sale.branch_id)
        .where(Branch.organization_id == user.organization_id)
        .options(
            selectinload(VoidRequest.sale),
            selectinload(VoidRequest.requested_by),
            selectinload(VoidRequest.approved_by),
        )
        .order_by(VoidRequest.created_at.desc(), VoidRequest.id.desc())
    )
    if branch_id is not None:
        stmt = stmt.where(Sale.branch_id == branch_id)
    if "status" in q:
        stmt = stmt.where(VoidRequest.status == q["status"])
    return jsonify(page_response(stmt, VoidOutSchema(), q["page"], q["per_page"]))


@void_bp.get("/void-requests/<int:void_id>")
@roles_required(*APPROVERS)
def get_void_request(void_id):
    """
    Get a void request
    ---
    tags:
      - Voids
    security:
      - Bearer: []
    parameters:
      - {name: void_id, in: path, type: integer, required: true}
    responses:
      200:
        description: Void request found
      404:
        description: Void request not found
    """
    return jsonify(VoidOutSchema().dump(_get_void_request(current_user(), void_id)))


@void_bp.post("/void-requests/<int:void_id>/approve-totp")
@roles_required(*APPROVERS)
def approve_void_totp(void_id):
    """
    Approve a void request with TOTP
    ---
    tags:
      - Voids
    security:
      - Bearer: []
    parameters:
      - {name: void_id, in: path, type: integer, required: true}
      - name: body
        in: body
        required: true
        schema:
          type: object
          required: [code]
          properties:
            code: {type: string}
    responses:
      200:
        description: Void request approved
      422:
        description: Invalid TOTP code
      409:
        description: TOTP is not configured
    """
    user = current_user()
    void_request = _get_void_request(user, void_id)
    data = parse_body(VoidTotpSchema())
    if not user.totp_secret:
        raise ApiError("Set up TOTP before approving void requests.", 409)
    if not totp.verify_code(user.totp_secret, data["code"]):
        raise ApiError("Invalid TOTP code.", 422)
    sale_service.approve_void(user, void_request, ApprovalMethod.TOTP)
    return jsonify(VoidOutSchema().dump(void_request))


@void_bp.post("/void-requests/<int:void_id>/approve")
@roles_required(*APPROVERS)
def approve_void_remote(void_id):
    """
    Approve a void request remotely
    ---
    tags:
      - Voids
    security:
      - Bearer: []
    parameters:
      - {name: void_id, in: path, type: integer, required: true}
    responses:
      200:
        description: Void request approved
      404:
        description: Void request not found
    """
    user = current_user()
    void_request = _get_void_request(user, void_id)
    sale_service.approve_void(user, void_request, ApprovalMethod.REMOTE)
    return jsonify(VoidOutSchema().dump(void_request))


@void_bp.post("/void-requests/<int:void_id>/reject")
@roles_required(*APPROVERS)
def reject_void(void_id):
    """
    Reject a void request
    ---
    tags:
      - Voids
    security:
      - Bearer: []
    parameters:
      - {name: void_id, in: path, type: integer, required: true}
    responses:
      200:
        description: Void request rejected
      404:
        description: Void request not found
    """
    user = current_user()
    void_request = _get_void_request(user, void_id)
    sale_service.reject_void(user, void_request)
    return jsonify(VoidOutSchema().dump(void_request))


def _get_void_request(user, void_id):
    void_request = db.session.scalar(
        select(VoidRequest)
        .join(Sale, Sale.id == VoidRequest.sale_id)
        .join(Branch, Branch.id == Sale.branch_id)
        .where(VoidRequest.id == void_id, Branch.organization_id == user.organization_id)
        .options(
            selectinload(VoidRequest.sale),
            selectinload(VoidRequest.requested_by),
            selectinload(VoidRequest.approved_by),
        )
    )
    if void_request is None:
        raise ApiError("Void request not found.", 404)
    if not user.sees_all_branches and void_request.sale.branch_id != user.branch_id:
        raise ApiError("Void request not found.", 404)
    return void_request


@void_bp.get("/approvers")
@roles_required(Role.CASHIER, Role.SUPERVISOR, Role.GENERAL_MANAGER)
def list_approvers():
    """
    List available void approvers
    ---
    tags:
      - Voids
    security:
      - Bearer: []
    responses:
      200:
        description: Eligible approver list
    """
    user = current_user()
    approvers = db.session.scalars(
        select(User).where(
            User.organization_id == user.organization_id,
            User.is_active.is_(True),
            User.totp_secret.isnot(None),
            User.id != user.id,
            or_(
                User.role == Role.GENERAL_MANAGER,
                and_(User.role == Role.SUPERVISOR, User.branch_id == user.branch_id),
            ),
        ).order_by(User.name)
    ).all()
    return jsonify([{"id": approver.id, "name": approver.name, "role": approver.role} for approver in approvers])