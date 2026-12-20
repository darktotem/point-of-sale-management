"""Checkout, receipts and the void workflow."""
from flask import Blueprint, jsonify
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from extensions import db
from models import Branch, Role, Sale
from schemas.sales import SaleCreateSchema, SaleOutSchema, SaleQuerySchema
from services import sale_service
from utils.dates import day_bounds
from utils.decorators import current_user, roles_required
from utils.errors import ApiError
from utils.pagination import page_response
from utils.scope import resolve_branch_id
from utils.validators import parse_body, parse_query

sales_bp = Blueprint("sales", __name__, url_prefix="/api")

SELLERS = (Role.CASHIER, Role.SUPERVISOR, Role.GENERAL_MANAGER)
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
