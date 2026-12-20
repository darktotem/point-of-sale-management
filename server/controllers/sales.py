"""Checkout, receipts and the void workflow."""
from operator import and_, or_

from flask import Blueprint, jsonify
from server.models.user import User
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from extensions import db
from models import ApprovalMethod, Branch, Role, Sale, VoidRequest
from schemas.sales import (
    SaleCreateSchema, SaleOutSchema, SaleQuerySchema, VoidCreateSchema, VoidOutSchema,
    VoidQuerySchema, VoidTotpSchema,
)
from services import sale_service
from utils import totp
from utils.dates import day_bounds
from utils.decorators import current_user, roles_required
from utils.errors import ApiError
from utils.pagination import page_response
from utils.scope import resolve_branch_id
from utils.validators import parse_body, parse_query

sales_bp = Blueprint("sales", __name__, url_prefix="/api")

SELLERS = (Role.CASHIER, Role.SUPERVISOR, Role.GENERAL_MANAGER)
APPROVERS = (Role.SUPERVISOR, Role.GENERAL_MANAGER)
MAX_TOTP_ATTEMPTS = 5


# ---------- sales ----------

@sales_bp.post("/sales")
@roles_required(*SELLERS)
def create_sale():
    user = current_user()
    data = parse_body(SaleCreateSchema())
    sale, created = sale_service.create_sale(user, data)
    # 201 = recorded now, 200 = this client_sale_id was already recorded (safe retry)
    return jsonify(SaleOutSchema().dump(sale)), (201 if created else 200)


@sales_bp.get("/sales")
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


@sales_bp.get("/sales/<int:sale_id>")
@roles_required(*SELLERS)
def get_sale(sale_id):
    return jsonify(SaleOutSchema().dump(_get_sale(current_user(), sale_id)))


@sales_bp.post("/sales/<int:sale_id>/void-requests")
@roles_required(Role.CASHIER, Role.SUPERVISOR)
def request_void(sale_id):
    user = current_user()
    sale = _get_sale(user, sale_id)
    data = parse_body(VoidCreateSchema())
    void_request = sale_service.request_void(user, sale, data["reason"])
    return jsonify(VoidOutSchema().dump(void_request)), 201


# ---------- void requests ----------


def _get_sale(user, sale_id):
    sale = db.session.scalar(
        select(Sale)
        .join(Branch, Branch.id == Sale.branch_id)
        .where(Sale.id == sale_id, Branch.organization_id == user.organization_id)
        .options(selectinload(Sale.items), selectinload(Sale.payments), selectinload(Sale.cashier))
    )
    if sale is None:
        raise ApiError("Sale not found.", 404)
    if user.role == Role.CASHIER and sale.cashier_id != user.id:
        raise ApiError("Sale not found.", 404)
    if not user.sees_all_branches and sale.branch_id != user.branch_id:
        raise ApiError("Sale not found.", 404)
    return sale


@sales_bp.get("/void-requests")
@roles_required(*APPROVERS)
def list_void_requests():
    user = current_user()
    q = parse_query(VoidQuerySchema())
    branch_id = resolve_branch_id(user, q.get("branch_id"))

    stmt = (
        select(VoidRequest)
        .join(Sale, Sale.id == VoidRequest.sale_id)
        .join(Branch, Branch.id == Sale.branch_id)
        .where(Branch.organization_id == user.organization_id)
        .options(selectinload(VoidRequest.sale), selectinload(VoidRequest.requested_by), selectinload(VoidRequest.approved_by))
        .order_by(VoidRequest.created_at.desc(), VoidRequest.id.desc())
    )
    if branch_id is not None:
        stmt = stmt.where(Sale.branch_id == branch_id)
    if "status" in q:
        stmt = stmt.where(VoidRequest.status == q["status"])

    return jsonify(page_response(stmt, VoidOutSchema(), q["page"], q["per_page"]))


@sales_bp.get("/void-requests/<int:void_id>")
@roles_required(*APPROVERS)
def get_void_request(void_id):
    user = current_user()
    void_request = _get_void_request(user, void_id)
    return jsonify(VoidOutSchema().dump(void_request))


@sales_bp.post("/void-requests/<int:void_id>/approve-totp")
@roles_required(*APPROVERS)
def approve_void_totp(void_id):
    user = current_user()
    void_request = _get_void_request(user, void_id)
    data = parse_body(VoidTotpSchema())

    if not user.totp_secret:
        raise ApiError("Set up TOTP before approving void requests.", 409)
    if not totp.verify_code(user.totp_secret, data["code"]):
        raise ApiError("Invalid TOTP code.", 422)

    sale_service.approve_void(user, void_request, ApprovalMethod.TOTP)
    return jsonify(VoidOutSchema().dump(void_request))


@sales_bp.post("/void-requests/<int:void_id>/approve")
@roles_required(*APPROVERS)
def approve_void_remote(void_id):
    user = current_user()
    void_request = _get_void_request(user, void_id)
    sale_service.approve_void(user, void_request, ApprovalMethod.REMOTE)
    return jsonify(VoidOutSchema().dump(void_request))


@sales_bp.post("/void-requests/<int:void_id>/reject")
@roles_required(*APPROVERS)
def reject_void(void_id):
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
        .options(selectinload(VoidRequest.sale), selectinload(VoidRequest.requested_by), selectinload(VoidRequest.approved_by))
    )
    if void_request is None:
        raise ApiError("Void request not found.", 404)
    if not user.sees_all_branches and void_request.sale.branch_id != user.branch_id:
        raise ApiError("Void request not found.", 404)
    return void_request

@sales_bp.get("/approvers")
@roles_required(*SELLERS)
def list_approvers():
    user = current_user()
    approvers = db.session.scalars(
        select(User).where(
            User.organization_id == user.organization_id, User.is_active.is_(True),
            User.totp_secret.isnot(None), User.id != user.id,
            or_(User.role == Role.GENERAL_MANAGER, and_(User.role == Role.SUPERVISOR, User.branch_id == user.branch_id)),
        ).order_by(User.name)
    ).all()
    return jsonify([{"id": u.id, "name": u.name, "role": u.role} for u in approvers])