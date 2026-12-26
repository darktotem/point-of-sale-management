"""Owner dashboard data: sales, stock movement, expiry alerts, branch comparison."""
from decimal import Decimal

from flask import Blueprint
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from extensions import db
from models import (
    Branch, MovementType, Payment, PaymentStatus, Role, Sale, SaleStatus,
    StockBatch, StockMovement, VoidRequest,
)
from schemas.report import AlertQuerySchema, ReportQuerySchema
from schemas.stock import BatchOutSchema
from services.expiry import alert_clause, annotate_tiers, tier_clause
from utils.dates import day_bounds, local_today
from utils.decorators import current_user, roles_required
from utils.errors import ApiError
from utils.scope import resolve_branch_id
from utils.validators import parse_query

reports_bp = Blueprint("reports", __name__, url_prefix="/api/reports")

REPORT_VIEWERS = (Role.GENERAL_MANAGER, Role.SUPERVISOR)
COUNTED = [SaleStatus.COMPLETED, SaleStatus.VOID_PENDING]  # sales that still count as revenue


def _money(value):
    return str(Decimal(str(value or 0)).quantize(Decimal("0.01")))


def _period(q):
    first, last = q.get("date_from"), q.get("date_to")
    if first and last and last < first:
        raise ApiError("date_to is before date_from.", 422)
    first = first or last or local_today()
    last = last or first
    return day_bounds(first, last)


@reports_bp.get("/summary")
@roles_required(*REPORT_VIEWERS)
def summary():
    """
    Get a dashboard summary
    ---
    tags:
      - Reports
    security:
      - Bearer: []
    parameters:
      - {name: branch_id, in: query, type: integer, required: false}
      - {name: date_from, in: query, type: string, format: date, required: false}
      - {name: date_to, in: query, type: string, format: date, required: false}
    responses:
      200:
        description: Sales, stock, expiry, payment, and void summary
    """
    user = current_user()
    q = parse_query(ReportQuerySchema())
    branch_id = resolve_branch_id(user, q.get("branch_id"))
    start, end = _period(q)
    date_from = q.get("date_from") or q.get("date_to") or local_today()
    date_to = q.get("date_to") or date_from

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

    movement_totals = {
        MovementType.RECEIVED: 0,
        MovementType.SOLD: 0,
        MovementType.RETURNED: 0,
        MovementType.WRITE_OFF_EXPIRED: 0,
        MovementType.WRITE_OFF_DAMAGED: 0,
    }
    movement_where = [
        Branch.organization_id == user.organization_id,
        StockMovement.created_at >= start,
        StockMovement.created_at < end,
    ]
    if branch_id is not None:
        movement_where.append(StockMovement.branch_id == branch_id)
    for movement_type, quantity in db.session.execute(
        select(StockMovement.movement_type, func.sum(StockMovement.quantity_change))
        .join(Branch, Branch.id == StockMovement.branch_id)
        .where(*movement_where)
        .group_by(StockMovement.movement_type)
    ):
        movement_totals[movement_type] = quantity or 0

    payment_where = [
        Branch.organization_id == user.organization_id,
        Sale.sold_at >= start,
        Sale.sold_at < end,
        Sale.status.in_(COUNTED),
        Payment.status == PaymentStatus.CONFIRMED,
    ]
    if branch_id is not None:
        payment_where.append(Sale.branch_id == branch_id)
    payments = {"cash": "0.00", "mpesa": "0.00"}
    for method, amount in db.session.execute(
        select(Payment.method, func.sum(Payment.amount))
        .join(Sale, Sale.id == Payment.sale_id)
        .join(Branch, Branch.id == Sale.branch_id)
        .where(*payment_where)
        .group_by(Payment.method)
    ):
        if method in payments:
            payments[method] = _money(amount)

    stock_where = [Branch.organization_id == user.organization_id]
    if branch_id is not None:
        stock_where.append(StockBatch.branch_id == branch_id)
    stock_units, stock_value = db.session.execute(
        select(
            func.coalesce(func.sum(StockBatch.quantity), 0),
            func.coalesce(func.sum(StockBatch.quantity * func.coalesce(StockBatch.unit_cost, 0)), 0),
        )
        .join(Branch, Branch.id == StockBatch.branch_id)
        .where(*stock_where)
    ).one()

    expiry = {}
    for tier in ("green", "yellow", "orange", "red", "none"):
        count, units = db.session.execute(
            select(
                func.count(StockBatch.id),
                func.coalesce(func.sum(StockBatch.quantity), 0),
            )
            .join(Branch, Branch.id == StockBatch.branch_id)
            .where(*stock_where, tier_clause(tier, user.organization))
        ).one()
        expiry[tier] = {"batches": count, "units": units}

    void_where = [
        Branch.organization_id == user.organization_id,
        VoidRequest.status == "pending",
    ]
    if branch_id is not None:
        void_where.append(Sale.branch_id == branch_id)
    pending_void_requests = db.session.scalar(
        select(func.count(VoidRequest.id))
        .join(Sale, Sale.id == VoidRequest.sale_id)
        .join(Branch, Branch.id == Sale.branch_id)
        .where(*void_where)
    )

    return {
        "period": {"from": date_from.isoformat(), "to": date_to.isoformat()},
        "branch_id": branch_id,
        "sales": sales,
        "net_sales": _money(net_total),
        "payments": payments,
        "stock_movements": movement_totals,
        "stock_on_hand": {"units": stock_units, "value_at_cost": _money(stock_value)},
        "expiry": expiry,
        "pending_void_requests": pending_void_requests,
    }


@reports_bp.get("/expiry-alerts")
@roles_required(*REPORT_VIEWERS)
def expiry_alerts():
    """
    List expiry alerts
    ---
    tags:
      - Reports
    security:
      - Bearer: []
    parameters:
      - {name: branch_id, in: query, type: integer, required: false}
      - {name: tier, in: query, type: string, required: false}
      - {name: page, in: query, type: integer, required: false, default: 1}
      - {name: per_page, in: query, type: integer, required: false, default: 20}
    responses:
      200:
        description: Paginated expiry alert batches
    """
    user = current_user()
    q = parse_query(AlertQuerySchema())
    branch_id = resolve_branch_id(user, q.get("branch_id"))
    where = [Branch.organization_id == user.organization_id, alert_clause(user.organization)]
    if branch_id is not None:
        where.append(StockBatch.branch_id == branch_id)

    stmt = (
        select(StockBatch)
        .join(Branch, Branch.id == StockBatch.branch_id)
        .join(StockBatch.product)
        .where(*where)
        .options(selectinload(StockBatch.product), selectinload(StockBatch.branch))
        .order_by(StockBatch.expiry_date.asc(), StockBatch.id.desc())
    )
    if "tier" in q:
        stmt = stmt.where(tier_clause(q["tier"], user.organization))

    total = db.session.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
    batches = db.session.scalars(
        stmt.limit(q["per_page"]).offset((q["page"] - 1) * q["per_page"])
    ).all()
    annotate_tiers(batches, user.organization)
    counts = {}
    for tier in ("yellow", "orange", "red"):
        batch_count, units = db.session.execute(
            select(func.count(StockBatch.id), func.coalesce(func.sum(StockBatch.quantity), 0))
            .join(Branch, Branch.id == StockBatch.branch_id)
            .where(*where, tier_clause(tier, user.organization))
        ).one()
        counts[tier] = {"batches": batch_count, "units": units}

    return {
        "items": BatchOutSchema(many=True).dump(batches),
        "page": q["page"],
        "per_page": q["per_page"],
        "total": total,
        "pages": -(-total // q["per_page"]),
        "counts": counts,
    }


@reports_bp.get("/branches")
@roles_required(Role.GENERAL_MANAGER)
def branch_comparison():
    """
    Compare branch performance
    ---
    tags:
      - Reports
    security:
      - Bearer: []
    parameters:
      - {name: date_from, in: query, type: string, format: date, required: false}
      - {name: date_to, in: query, type: string, format: date, required: false}
    responses:
      200:
        description: Branch sales and stock comparison
      403:
        description: General manager role required
    """
    user = current_user()
    q = parse_query(ReportQuerySchema())
    start, end = _period(q)
    date_from = q.get("date_from") or q.get("date_to") or local_today()
    date_to = q.get("date_to") or date_from

    branches = db.session.scalars(
        select(Branch)
        .where(Branch.organization_id == user.organization_id)
        .order_by(Branch.name)
    ).all()
    rows = db.session.execute(
        select(Sale.branch_id, func.count(Sale.id), func.sum(Sale.total))
        .join(Branch, Branch.id == Sale.branch_id)
        .where(
            Branch.organization_id == user.organization_id,
            Sale.sold_at >= start,
            Sale.sold_at < end,
            Sale.status.in_(COUNTED),
        )
        .group_by(Sale.branch_id)
    ).all()
    sales_by_branch = {
        branch_id: (count, Decimal(str(total or 0)))
        for branch_id, count, total in rows
    }
    comparison = [
        {
            "branch_id": branch.id,
            "branch_name": branch.name,
            "sales_count": sales_by_branch.get(branch.id, (0, Decimal("0")))[0],
            "net_sales": _money(sales_by_branch.get(branch.id, (0, Decimal("0")))[1]),
        }
        for branch in branches
    ]
    unified_count = sum(item["sales_count"] for item in comparison)
    unified_total = sum((sales_by_branch.get(branch.id, (0, Decimal("0")))[1] for branch in branches), Decimal("0"))

    return {
        "period": {"from": date_from.isoformat(), "to": date_to.isoformat()},
        "branches": comparison,
        "unified": {"sales_count": unified_count, "net_sales": _money(unified_total)},
    }