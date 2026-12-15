"""Owner dashboard data: sales, stock movement, expiry alerts, branch comparison."""
from decimal import Decimal

from flask import Blueprint, jsonify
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
    move_where = [Branch.organization_id == user.organization_id, StockMovement.created_at >= start, StockMovement.created_at < end]
    if branch_id is not None:
        move_where.append(StockMovement.branch_id == branch_id)
    movements = {
        mtype: int(units)
        for mtype, units in db.session.execute(
            select(StockMovement.movement_type, func.sum(StockMovement.quantity_change))
            .join(Branch, Branch.id == StockMovement.branch_id).where(*move_where).group_by(StockMovement.movement_type)
        ).all()
    }

    # Stock on hand right now
    batch_where = [Branch.organization_id == user.organization_id, StockBatch.quantity > 0]
    if branch_id is not None:
        batch_where.append(StockBatch.branch_id == branch_id)
    units, value = db.session.execute(
        select(
            func.coalesce(func.sum(StockBatch.quantity), 0),
            func.coalesce(func.sum(StockBatch.quantity * func.coalesce(StockBatch.unit_cost, 0)), 0),
        ).join(Branch, Branch.id == StockBatch.branch_id).where(*batch_where)
    ).one()

    # Expiry tiers right now
    expiry = {}
    for tier in ("green", "yellow", "orange", "red", "none"):
        batches, tier_units = db.session.execute(
            select(func.count(StockBatch.id), func.coalesce(func.sum(StockBatch.quantity), 0))
            .join(Branch, Branch.id == StockBatch.branch_id).where(*batch_where, tier_clause(tier, org))
        ).one()
        expiry[tier] = {"batches": batches, "units": int(tier_units)}

    pending_voids = db.session.scalar(
        select(func.count(VoidRequest.id))
        .join(Sale, Sale.id == VoidRequest.sale_id).join(Branch, Branch.id == Sale.branch_id)
        .where(
            Branch.organization_id == user.organization_id, VoidRequest.status == VoidStatus.PENDING,
            *([Sale.branch_id == branch_id] if branch_id is not None else []),
        )
    )

    return jsonify({
        "period": {"from": first_day, "to": last_day},
        "branch_id": branch_id,  # null = all branches combined
        "sales": sales,
        "net_sales": _money(net_total),  # completed + awaiting-void; excludes voided
        "payments": payments,
        "stock_movements": movements,
        "stock_on_hand": {"units": int(units), "value_at_cost": _money(value)},
        "expiry": expiry,
        "pending_void_requests": pending_voids,
    })


@bp.get("/expiry-alerts")
@roles_required(Role.GENERAL_MANAGER, Role.STOCK_MANAGER, Role.SUPERVISOR)
def expiry_alerts():
    """Yellow, orange and red batches that still have stock, most urgent first."""
    user = current_user()
    org = user.organization
    q = parse_query(AlertQuerySchema())
    branch_id = resolve_branch_id(user, q.get("branch_id"))

    base = [
        Product.organization_id == user.organization_id, StockBatch.quantity > 0,
        *([StockBatch.branch_id == branch_id] if branch_id is not None else []),
    ]

    counts = {}
    for tier in ("yellow", "orange", "red"):
        batches, units = db.session.execute(
            select(func.count(StockBatch.id), func.coalesce(func.sum(StockBatch.quantity), 0))
            .join(Product, Product.id == StockBatch.product_id).where(*base, tier_clause(tier, org))
        ).one()
        counts[tier] = {"batches": batches, "units": int(units)}

    condition = tier_clause(q["tier"], org) if "tier" in q else alert_clause(org)
    stmt = (
        select(StockBatch)
        .join(Product, Product.id == StockBatch.product_id)
        .where(*base, condition)
        .options(selectinload(StockBatch.product))
        .order_by(StockBatch.expiry_date.asc(), StockBatch.id.asc())
    )
    total = db.session.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
    batches = db.session.scalars(stmt.limit(q["per_page"]).offset((q["page"] - 1) * q["per_page"])).all()
    annotate_tiers(batches, org)

    return jsonify({
        "counts": counts,
        "items": BatchOutSchema().dump(batches, many=True),
        "page": q["page"], "per_page": q["per_page"], "total": total,
        "pages": -(-total // q["per_page"]),
    })


@bp.get("/branches")
@roles_required(Role.GENERAL_MANAGER)
def branch_comparison():
    """Sales per branch for the period, plus the unified total."""
    user = current_user()
    q = parse_query(ReportQuerySchema())
    start, end, first_day, last_day = _period(q)

    rows = db.session.execute(
        select(Branch.id, Branch.name, func.count(Sale.id), func.sum(Sale.total))
        .outerjoin(
            Sale,
            and_(Sale.branch_id == Branch.id, Sale.status.in_(COUNTED), Sale.sold_at >= start, Sale.sold_at < end),
        )
        .where(Branch.organization_id == user.organization_id)
        .group_by(Branch.id, Branch.name)
        .order_by(Branch.name)
    ).all()

    branches = [
        {"branch_id": bid, "branch_name": name, "sales_count": count, "net_sales": _money(total)}
        for bid, name, count, total in rows
    ]
    return jsonify({
        "period": {"from": first_day, "to": last_day},
        "branches": branches,
        "unified": {
            "sales_count": sum(b["sales_count"] for b in branches),
            "net_sales": _money(sum(Decimal(b["net_sales"]) for b in branches)),
        },
    })
