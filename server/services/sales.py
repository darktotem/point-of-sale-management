"""Checkout and the void workflow. Each public function is one transaction."""
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from extensions import db
from models import (
    ApprovalMethod, CashierShift, Payment, PaymentMethod, PaymentStatus, Product, Sale,
    SaleItem, SaleStatus, VoidRequest, VoidStatus,
)
from services import stock_service
from utils.audit import log_action
from utils.dates import to_utc
from utils.errors import ApiError
from utils.scope import resolve_branch_id

CENTS = Decimal("0.01")


def _existing_sale(user, client_sale_id):
    sale = db.session.scalar(select(Sale).where(Sale.client_sale_id == client_sale_id))
    if sale is not None and sale.cashier_id != user.id:
        raise ApiError("This client_sale_id is already used by another sale.", 409)
    return sale


def create_sale(user, data):
    """Returns (sale, created). created=False means this exact sale was already
    recorded (a retried offline sync), so nothing new was written."""
    branch_id = resolve_branch_id(user, data.get("branch_id"), required=True)

    existing = _existing_sale(user, data["client_sale_id"])
    if existing is not None:
        return existing, False

    # Merge repeated lines for the same product.
    wanted = {}
    for line in data["items"]:
        wanted[line["product_id"]] = wanted.get(line["product_id"], 0) + line["quantity"]

    products = {
        p.id: p
        for p in db.session.scalars(
            select(Product).where(
                Product.id.in_(list(wanted)),
                Product.organization_id == user.organization_id,
                Product.is_active.is_(True),
            )
        )
    }
    missing = sorted(set(wanted) - set(products))
    if missing:
        raise ApiError("Some products were not found or are inactive.", 422, {"product_ids": missing})

    unpriced = [p.name for p in products.values() if p.price <= 0]
    if unpriced:
        raise ApiError("These products have no price yet. Ask the general manager to set it.", 422, {"products": unpriced})

    # Prices always come from the product table, never from the client.
    lines = []
    total = Decimal("0.00")
    for product_id in sorted(wanted):  # fixed order avoids deadlocks between tills
        product = products[product_id]
        quantity = wanted[product_id]
        line_total = (product.price * quantity).quantize(CENTS)
        lines.append((product, quantity, line_total))
        total += line_total

    paid = sum((p["amount"] for p in data["payments"]), Decimal("0.00")).quantize(CENTS)
    if paid != total:
        raise ApiError("Payments must add up to the sale total.", 422, {"total": str(total), "paid": str(paid)})

    codes = [p["mpesa_code"] for p in data["payments"] if p["method"] == PaymentMethod.MPESA]
    if len(set(codes)) != len(codes):
        raise ApiError("The same M-Pesa code was entered twice.", 422)
    if codes:
        used = db.session.scalars(select(Payment.mpesa_code).where(Payment.mpesa_code.in_(codes))).all()
        if used:
            raise ApiError("Some M-Pesa codes were already used.", 422, {"mpesa_codes": used})

    sold_at = to_utc(data["sold_at"]) if data.get("sold_at") else datetime.now(timezone.utc)
    shift = db.session.scalar(
        select(CashierShift).where(
            CashierShift.cashier_id == user.id,
            CashierShift.branch_id == branch_id,
            CashierShift.opened_at <= sold_at,
            (CashierShift.closed_at.is_(None) | (CashierShift.closed_at >= sold_at)),
        )
        .order_by(CashierShift.opened_at.desc())
    )
    sale = Sale(
        client_sale_id=data["client_sale_id"],
        branch_id=branch_id,
        cashier_id=user.id,
        shift_id=shift.id if shift else None,
        total=total,
        status=SaleStatus.COMPLETED,
        sold_at=sold_at,
    )
    db.session.add(sale)
    db.session.flush()

    for product, quantity, line_total in lines:
        db.session.add(
            SaleItem(
                sale_id=sale.id,
                product_id=product.id,
                product_name=product.name,
                unit_price=product.price,
                quantity=quantity,
                line_total=line_total,
            )
        )
        stock_service.deduct_fefo(user, branch_id, product, quantity, sale.id)

    for payment in data["payments"]:
        db.session.add(
            Payment(
                sale_id=sale.id,
                method=payment["method"],
                amount=payment["amount"],
                status=PaymentStatus.CONFIRMED,
                mpesa_code=payment.get("mpesa_code"),
                mpesa_phone=payment.get("mpesa_phone"),
            )
        )

    db.session.flush()
    log_action(
        user,
        "sale_created",
        "sale",
        sale.id,
        after={"total": str(total), "client_sale_id": sale.client_sale_id},
        branch_id=branch_id,
    )
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        existing = _existing_sale(user, data["client_sale_id"])
        if existing is not None:
            return existing, False
        raise
    return sale, True


def request_void(user, sale, reason):
        if sale.status != SaleStatus.COMPLETED:
            raise ApiError("Only completed sales can be voided.", 409)

        existing = db.session.scalar(
            select(VoidRequest.id).where(
                VoidRequest.sale_id == sale.id,
                VoidRequest.status == VoidStatus.PENDING,
            )
        )
        if existing:
            raise ApiError("A pending void request already exists for this sale.", 409)

        void_request = VoidRequest(
            sale_id=sale.id,
            requested_by_id=user.id,
            reason=reason,
            status=VoidStatus.PENDING,
        )
        sale.status = SaleStatus.VOID_PENDING
        db.session.add(void_request)
        db.session.flush()
        log_action(
            user,
            "void_requested",
            "void_request",
            void_request.id,
            after={"sale_id": sale.id, "reason": reason},
            branch_id=sale.branch_id,
        )
        db.session.commit()
        return void_request


def approve_void(user, void_request, approval_method):
        if void_request.status != VoidStatus.PENDING:
            raise ApiError("This void request has already been resolved.", 409)

        sale = db.session.get(Sale, void_request.sale_id)
        if sale is None:
            raise ApiError("Sale not found.", 404)

        void_request.resolve(VoidStatus.APPROVED, user.id, approval_method)
        sale.status = SaleStatus.VOIDED

        for item in sale.items:
            product = db.session.get(Product, item.product_id)
            if product is None:
                raise ApiError("A sold product no longer exists.", 409)
            stock_service.reverse_sale_item(user, sale.branch_id, product, item.quantity, sale.id)

        db.session.flush()
        log_action(
            user,
            "void_approved",
            "void_request",
            void_request.id,
            after={"sale_id": sale.id, "approval_method": approval_method},
            branch_id=sale.branch_id,
        )
        db.session.commit()
        return void_request


def reject_void(user, void_request):
        if void_request.status != VoidStatus.PENDING:
            raise ApiError("This void request has already been resolved.", 409)

        void_request.resolve(VoidStatus.REJECTED, user.id, None)
        sale = db.session.get(Sale, void_request.sale_id)
        if sale is not None:
            sale.status = SaleStatus.COMPLETED

        db.session.flush()
        log_action(
            user,
            "void_rejected",
            "void_request",
            void_request.id,
            after={"sale_id": void_request.sale_id},
            branch_id=sale.branch_id if sale else None,
        )
        db.session.commit()
        return void_request