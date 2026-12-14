"""Owner dashboard data: sales, stock movement, expiry alerts, branch comparison."""
from decimal import Decimal

from flask import Blueprint, jsonify
from server.utils.validators import parse_query
from sqlalchemy import and_, func, select
from sqlalchemy.orm import selectinload

from extensions import db
from models import (
    Branch, Payment, PaymentStatus, Product, Role, Sale, SaleStatus, StockBatch, StockMovement,
    VoidRequest, VoidStatus,
)
from schemas.report import AlertQuerySchema, ReportQuerySchema
from schemas.stock import BatchOutSchema
from services.expiry import alert_clause, annotate_tiers, tier_clause
from utils.dates import day_bounds, local_today
from utils.decorators import current_user, roles_required
from utils.errors import ApiError
from utils.scope import resolve_branch_id
from utils.validators import parse_query

bp = Blueprint("reports", __name__, url_prefix="/api/reports")

REPORT_VIEWERS = (Role.GENERAL_MANAGER, Role.SUPERVISOR)
COUNTED = [SaleStatus.COMPLETED, SaleStatus.VOID_PENDING]  # sales that still count as revenue


def _money(value):
    return str(Decimal(str(value or 0)).quantize(Decimal("0.01")))


def _period(q):
    first, last = q.get("date_from"), q.get("date_to")
    if first and last and last < first:
        raise ApiError("date_to is before date_from.", 422)
    start, end = day_bounds(first, last)
    return start, end, (first or local_today()), (last or first or local_today())


@bp.get("/summary")
@roles_required(*REPORT_VIEWERS)
def summary():
    """What came in, what went out, what's left, and what needs attention.
    Branch staff see their own branch; the general manager sees all or one."""
    user = current_user()
    org = user.organization
    q = parse_query(ReportQuerySchema())
    branch_id = resolve_branch_id(user, q.get("branch_id"))
    start, end, first_day, last_day = _period(q)

    sale_where = [Branch.organization_id == user.organization_id, Sale.sold_at >= start, Sale.sold_at < end]
    if branch_id is not None:
        sale_where.append(Sale.branch_id == branch_id)

    # Sales by status
    sales = {s: {"count": 0, "total": "0.00"} for s in (SaleStatus.COMPLETED, SaleStatus.VOID_PENDING, SaleStatus.VOIDED)}
    rows = db.session.execute(
        select(Sale.status, func.count(Sale.id), func.sum(Sale.total))
        .join(Branch, Branch.id == Sale.branch_id).where(*sale_where).group_by(Sale.status)
    ).all()
    net_total = Decimal("0")
    for status, count, total in rows:
        sales[status] = {"count": count, "total": _money(total)}
        if status in COUNTED:
            net_total += Decimal(str(total or 0))

    # Money received, by method
    pay_rows = db.session.execute(
        select(Payment.method, func.sum(Payment.amount))
        .join(Sale, Sale.id == Payment.sale_id).join(Branch, Branch.id == Sale.branch_id)
        .where(*sale_where, Sale.status.in_(COUNTED), Payment.status == PaymentStatus.CONFIRMED)
        .group_by(Payment.method)
    ).all()
    payments = {method: _money(total) for method, total in pay_rows}

    # Stock movement in the period (net units per type)