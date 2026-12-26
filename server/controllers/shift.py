from datetime import datetime, timezone
from decimal import Decimal

from flask import Blueprint, jsonify
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from extensions import db
from models import Branch, CashierShift, Payment, PaymentStatus, Role, Sale, SaleStatus
from schemas.shift import CloseShiftSchema, OpenShiftSchema, ShiftOutSchema, ShiftQuerySchema
from utils.audit import log_action
from utils.decorators import current_user, roles_required
from utils.errors import ApiError
from utils.scope import resolve_branch_id
from utils.validators import parse_body, parse_query

shifts_bp = Blueprint("shifts", __name__, url_prefix="/api/shifts")
SHIFT_USERS = (Role.CASHIER, Role.SUPERVISOR, Role.GENERAL_MANAGER)
SHIFT_READERS = (*SHIFT_USERS, Role.STORE_MANAGER)


def _cash_sales(shift):
    return db.session.scalar(
        select(func.coalesce(func.sum(Payment.amount), 0))
        .join(Sale, Sale.id == Payment.sale_id)
        .where(
            Sale.shift_id == shift.id,
            Sale.status.in_([SaleStatus.COMPLETED, SaleStatus.VOID_PENDING]),
            Payment.method == "cash",
            Payment.status == PaymentStatus.CONFIRMED,
        )
    )


def _prepare_shift(shift):
    expected = Decimal(str(shift.opening_cash)) + Decimal(str(_cash_sales(shift)))
    shift.expected_cash = expected.quantize(Decimal("0.01"))
    shift.difference = (
        (Decimal(str(shift.closing_cash)) - shift.expected_cash).quantize(Decimal("0.01"))
        if shift.closing_cash is not None
        else None
    )
    return shift


def _get_shift(user, shift_id):
    shift = db.session.scalar(
        select(CashierShift)
        .join(Branch, Branch.id == CashierShift.branch_id)
        .where(CashierShift.id == shift_id, Branch.organization_id == user.organization_id)
        .options(selectinload(CashierShift.branch), selectinload(CashierShift.cashier))
    )
    if shift is None:
        raise ApiError("Shift not found.", 404)
    resolve_branch_id(user, shift.branch_id)
    if user.role != Role.GENERAL_MANAGER and shift.cashier_id != user.id:
        raise ApiError("Shift not found.", 404)
    return _prepare_shift(shift)


@shifts_bp.post("/open")
@roles_required(*SHIFT_USERS)
def open_shift():
    """
    Open a cashier shift
    ---
    tags:
      - Shifts
    security:
      - Bearer: []
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required: [opening_cash]
          properties:
            opening_cash: {type: number}
            branch_id: {type: integer}
            notes: {type: string}
    responses:
      201:
        description: Shift opened
      409:
        description: Shift already open or branch inactive
    """
    user = current_user()
    data = parse_body(OpenShiftSchema())
    branch_id = resolve_branch_id(user, data.get("branch_id"), required=True)
    branch = db.session.get(Branch, branch_id)
    if not branch.is_active:
        raise ApiError("Cannot open a shift at an inactive branch.", 409)

    active = db.session.scalar(
        select(CashierShift.id).where(
            CashierShift.cashier_id == user.id,
            CashierShift.closed_at.is_(None),
        )
    )
    if active is not None:
        raise ApiError("You already have an open shift.", 409)

    shift = CashierShift(
        branch_id=branch_id,
        cashier_id=user.id,
        opened_at=datetime.now(timezone.utc),
        opening_cash=data["opening_cash"],
        notes=data.get("notes"),
    )
    db.session.add(shift)
    db.session.flush()
    log_action(
        user,
        "shift_opened",
        "shift",
        shift.id,
        after={"opening_cash": str(shift.opening_cash)},
        branch_id=branch_id,
    )
    db.session.commit()
    return jsonify(ShiftOutSchema().dump(_prepare_shift(shift))), 201


@shifts_bp.get("/current")
@roles_required(*SHIFT_USERS)
def current_shift():
    """
    Get the current user's open shift
    ---
    tags:
      - Shifts
    security:
      - Bearer: []
    responses:
      200:
        description: Current shift
      404:
        description: No open shift
    """
    user = current_user()
    shift = db.session.scalar(
        select(CashierShift)
        .where(CashierShift.cashier_id == user.id, CashierShift.closed_at.is_(None))
        .options(selectinload(CashierShift.branch), selectinload(CashierShift.cashier))
    )
    if shift is None:
        raise ApiError("There is no open shift.", 404)
    return jsonify(ShiftOutSchema().dump(_prepare_shift(shift)))


@shifts_bp.post("/<int:shift_id>/close")
@roles_required(*SHIFT_USERS)
def close_shift(shift_id):
    """
    Close a cashier shift
    ---
    tags:
      - Shifts
    security:
      - Bearer: []
    parameters:
      - {name: shift_id, in: path, type: integer, required: true}
      - name: body
        in: body
        required: true
        schema:
          type: object
          required: [closing_cash]
          properties:
            closing_cash: {type: number}
            notes: {type: string}
    responses:
      200:
        description: Shift closed
      404:
        description: Shift not found
      409:
        description: Shift already closed
    """
    user = current_user()
    shift = _get_shift(user, shift_id)
    if shift.closed_at is not None:
        raise ApiError("This shift is already closed.", 409)

    data = parse_body(CloseShiftSchema())
    shift.closing_cash = data["closing_cash"]
    shift.closed_at = datetime.now(timezone.utc)
    shift.notes = data.get("notes", shift.notes)
    _prepare_shift(shift)
    log_action(
        user,
        "shift_closed",
        "shift",
        shift.id,
        after={
            "closing_cash": str(shift.closing_cash),
            "expected_cash": str(shift.expected_cash),
            "difference": str(shift.difference),
        },
        branch_id=shift.branch_id,
    )
    db.session.commit()
    return jsonify(ShiftOutSchema().dump(shift))


@shifts_bp.get("")
@roles_required(*SHIFT_READERS)
def list_shifts():
    """
    List cashier shifts
    ---
    tags:
      - Shifts
    security:
      - Bearer: []
    parameters:
      - {name: branch_id, in: query, type: integer, required: false}
      - {name: cashier_id, in: query, type: integer, required: false}
      - {name: date_from, in: query, type: string, format: date, required: false}
      - {name: date_to, in: query, type: string, format: date, required: false}
      - {name: page, in: query, type: integer, required: false, default: 1}
      - {name: per_page, in: query, type: integer, required: false, default: 20}
    responses:
      200:
        description: Paginated shift list
    """
    user = current_user()
    q = parse_query(ShiftQuerySchema())
    branch_id = resolve_branch_id(user, q.get("branch_id"))
    stmt = (
        select(CashierShift)
        .join(Branch, Branch.id == CashierShift.branch_id)
        .where(Branch.organization_id == user.organization_id)
        .options(selectinload(CashierShift.branch), selectinload(CashierShift.cashier))
        .order_by(CashierShift.opened_at.desc(), CashierShift.id.desc())
    )
    if branch_id is not None:
        stmt = stmt.where(CashierShift.branch_id == branch_id)
    if user.role == Role.CASHIER:
        stmt = stmt.where(CashierShift.cashier_id == user.id)
    elif "cashier_id" in q:
        stmt = stmt.where(CashierShift.cashier_id == q["cashier_id"])
    if q.get("status") == "open":
        stmt = stmt.where(CashierShift.closed_at.is_(None))
    elif q.get("status") == "closed":
        stmt = stmt.where(CashierShift.closed_at.isnot(None))

    total = db.session.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
    shifts = db.session.scalars(
        stmt.limit(q["per_page"]).offset((q["page"] - 1) * q["per_page"])
    ).all()
    for shift in shifts:
        _prepare_shift(shift)
    return jsonify({
        "items": ShiftOutSchema(many=True).dump(shifts),
        "page": q["page"],
        "per_page": q["per_page"],
        "total": total,
        "pages": -(-total // q["per_page"]),
    })