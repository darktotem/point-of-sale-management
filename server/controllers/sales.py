"""Checkout, receipts and the void workflow."""
from flask import Blueprint, jsonify
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from extensions import db
from models import ApprovalMethod, Branch, Role, Sale, User, VoidRequest
from schemas.sales import (
    SaleCreateSchema, SaleOutSchema, SaleQuerySchema, VoidCreateSchema, VoidOutSchema,
    VoidQuerySchema, VoidTotpSchema,
)
from services import sale_service
from utils import totp
from utils.dates import day_bounds
from utils.decorators import current_user, login_required, roles_required
from utils.errors import ApiError
from utils.pagination import page_response
from utils.scope import resolve_branch_id
from utils.validators import parse_body, parse_query

bp = Blueprint("sales", __name__, url_prefix="/api")

SELLERS = (Role.CASHIER, Role.SUPERVISOR, Role.GENERAL_MANAGER)
APPROVERS = (Role.SUPERVISOR, Role.GENERAL_MANAGER)
MAX_TOTP_ATTEMPTS = 5


# ---------- sales ----------

@bp.post("/sales")
@roles_required(*SELLERS)
def create_sale():
    user = current_user()
    data = parse_body(SaleCreateSchema())
    sale, created = sale_service.create_sale(user, data)
    # 201 = recorded now, 200 = this client_sale_id was already recorded (safe retry)
    return jsonify(SaleOutSchema().dump(sale)), (201 if created else 200)


@bp.get("/sales")
@roles_required(*SELLERS)
def list_sales():
    user = current_user()
    q = parse_query(SaleQuerySchema())
    branch_id = resolve_branch_id(user, q.get("branch_id"))

    stmt = (
        select(Sale)
        .join(Branch, Branch.id == Sale.branch_id)
        .where(Branch.organization_id == user.organization_id)
        .options(selectinload(Sale.items), selectinload(Sale.payments), selectinload(Sale.cashier))
        .order_by(Sale.sold_at.desc(), Sale.id.desc())
    )
    if branch_id is not None:
        stmt = stmt.where(Sale.branch_id == branch_id)
    if user.role == Role.CASHIER:
        stmt = stmt.where(Sale.cashier_id == user.id)  # cashiers see their own receipts only
    elif "cashier_id" in q:
        stmt = stmt.where(Sale.cashier_id == q["cashier_id"])
    if "status" in q:
        stmt = stmt.where(Sale.status == q["status"])
    if "date_from" in q or "date_to" in q:
        start, end = day_bounds(q.get("date_from"), q.get("date_to") or q.get("date_from"))
        if "date_from" not in q:  # only date_to given: everything up to that day
            stmt = stmt.where(Sale.sold_at < end)
        else:
            stmt = stmt.where(Sale.sold_at >= start, Sale.sold_at < end)

    return jsonify(page_response(stmt, SaleOutSchema(), q["page"], q["per_page"]))


@bp.get("/sales/<int:sale_id>")
@roles_required(*SELLERS)
def get_sale(sale_id):
    return jsonify(SaleOutSchema().dump(_get_sale(current_user(), sale_id)))


@bp.post("/sales/<int:sale_id>/void-requests")
@roles_required(Role.CASHIER, Role.SUPERVISOR)
def request_void(sale_id):
    user = current_user()
    sale = _get_sale(user, sale_id)
    data = parse_body(VoidCreateSchema())
    void_request = sale_service.request_void(user, sale, data["reason"])
    return jsonify(VoidOutSchema().dump(void_request)), 201


# ---------- void requests ----------

@bp.get("/void-requests")
@roles_required(*SELLERS)
def list_void_requests():
    user = current_user()
    q = parse_query(VoidQuerySchema())
    branch_id = resolve_branch_id(user, q.get("branch_id"))

    stmt = (
        select(VoidRequest)
        .join(Sale, Sale.id == VoidRequest.sale_id)
        .join(Branch, Branch.id == Sale.branch_id)
        .where(Branch.organization_id == user.organization_id)
        .options(
            selectinload(VoidRequest.sale), selectinload(VoidRequest.requested_by),
            selectinload(VoidRequest.approved_by),
        )
        .order_by(VoidRequest.created_at.desc(), VoidRequest.id.desc())
    )
    if branch_id is not None:
        stmt = stmt.where(Sale.branch_id == branch_id)
    if user.role == Role.CASHIER:
        stmt = stmt.where(VoidRequest.requested_by_id == user.id)
    if "status" in q:
        stmt = stmt.where(VoidRequest.status == q["status"])

    return jsonify(page_response(stmt, VoidOutSchema(), q["page"], q["per_page"]))


@bp.post("/void-requests/<int:void_id>/approve")
@roles_required(*APPROVERS)
def approve_void(void_id):
    """Supervisor / general manager approves from their own logged-in account
    (works from another location too)."""
    user = current_user()
    void_request = _get_void_request(user, void_id)
    sale_service.approve_void(user, void_request, ApprovalMethod.REMOTE)
    return jsonify(VoidOutSchema().dump(void_request))


@bp.post("/void-requests/<int:void_id>/approve-totp")
@roles_required(*SELLERS)
def approve_void_with_code(void_id):
    """Supervisor standing at the till reads out the 6-digit code from their phone.
    The cashier's session submits it; the supervisor never types a password at the till."""
    user = current_user()
    void_request = _get_void_request(user, void_id)
    data = parse_body(VoidTotpSchema())

    if void_request.failed_attempts >= MAX_TOTP_ATTEMPTS:
        raise ApiError("Too many wrong codes. Ask a supervisor to approve from their own account.", 423)

    supervisor = db.session.get(User, data["supervisor_id"])
    if not _valid_approver(supervisor, user, void_request) or not totp.verify_code(supervisor.totp_secret, data["code"]):
        void_request.failed_attempts += 1
        db.session.commit()  # keep the count even though we are refusing
        raise ApiError("Invalid approver or code.", 403)

    sale_service.approve_void(supervisor, void_request, ApprovalMethod.TOTP)
    return jsonify(VoidOutSchema().dump(void_request))


@bp.post("/void-requests/<int:void_id>/reject")
@roles_required(*APPROVERS)
def reject_void(void_id):
    user = current_user()
    void_request = _get_void_request(user, void_id)
    sale_service.reject_void(user, void_request)
    return jsonify(VoidOutSchema().dump(void_request))


# ---------- helpers ----------

def _get_sale(user, sale_id):
    sale = db.session.get(Sale, sale_id)
    if sale is None:
        raise ApiError("Sale not found.", 404)
    resolve_branch_id(user, sale.branch_id)  # outside the user's branches -> 403/404
    if user.role == Role.CASHIER and sale.cashier_id != user.id:
        raise ApiError("Sale not found.", 404)
    return sale


def _get_void_request(user, void_id):
    void_request = db.session.get(VoidRequest, void_id)
    if void_request is None:
        raise ApiError("Void request not found.", 404)
    resolve_branch_id(user, void_request.sale.branch_id)
    if user.role == Role.CASHIER and void_request.requested_by_id != user.id:
        raise ApiError("Void request not found.", 404)
    return void_request


def _valid_approver(supervisor, requester, void_request):
    """Same organization, active, right role, covers this sale's branch, has an
    authenticator, and is not the person who asked for the void."""
    if supervisor is None or not supervisor.is_active or not supervisor.totp_secret:
        return False
    if supervisor.organization_id != requester.organization_id or supervisor.id == void_request.requested_by_id:
        return False
    if supervisor.role == Role.GENERAL_MANAGER:
        return True
    return supervisor.role == Role.SUPERVISOR and supervisor.branch_id == void_request.sale.branch_id
