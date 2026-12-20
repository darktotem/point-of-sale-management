from decimal import Decimal

from flask import Blueprint, jsonify
from sqlalchemy import case, func, or_, select
from sqlalchemy.orm import selectinload

from extensions import db
from models import CreditEntry, Customer, Role
from schemas.common import PageQuerySchema
from schemas.customer import (
    CreditEntryCreateSchema,
    CreditEntryOutSchema,
    CustomerCreateSchema,
    CustomerOutSchema,
    CustomerQuerySchema,
    CustomerUpdateSchema,
)
from utils.audit import log_action
from utils.decorators import current_user, roles_required
from utils.errors import ApiError
from utils.scope import get_in_org_or_404
from utils.validators import parse_body, parse_query

customers_bp = Blueprint("customers", __name__, url_prefix="/api/customers")
CUSTOMER_READERS = (Role.GENERAL_MANAGER, Role.STORE_MANAGER, Role.SUPERVISOR, Role.CASHIER)
CUSTOMER_MANAGERS = (Role.GENERAL_MANAGER, Role.STORE_MANAGER)


def _balance_expression():
    return func.coalesce(
        func.sum(
            case(
                (CreditEntry.direction == "charge", CreditEntry.amount),
                else_=-CreditEntry.amount,
            )
        ),
        0,
    )


def _attach_balances(customers):
    if not customers:
        return
    ids = [customer.id for customer in customers]
    balances = dict(
        db.session.execute(
            select(CreditEntry.customer_id, _balance_expression())
            .where(CreditEntry.customer_id.in_(ids))
            .group_by(CreditEntry.customer_id)
        ).all()
    )
    for customer in customers:
        customer.balance = Decimal(str(balances.get(customer.id, 0))).quantize(Decimal("0.01"))


def _get_customer(user, customer_id):
    customer = db.session.scalar(
        select(Customer)
        .where(Customer.id == customer_id, Customer.organization_id == user.organization_id)
    )
    if customer is None:
        raise ApiError("Customer not found.", 404)
    _attach_balances([customer])
    return customer


@customers_bp.get("")
@roles_required(*CUSTOMER_READERS)
def list_customers():
    user = current_user()
    q = parse_query(CustomerQuerySchema())
    stmt = (
        select(Customer)
        .where(Customer.organization_id == user.organization_id)
        .order_by(Customer.name, Customer.id)
    )
    if q["active_only"]:
        stmt = stmt.where(Customer.is_active.is_(True))
    if q.get("search"):
        pattern = f"%{q['search']}%"
        stmt = stmt.where(or_(Customer.name.ilike(pattern), Customer.phone.ilike(pattern)))

    total = db.session.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
    customers = db.session.scalars(
        stmt.limit(q["per_page"]).offset((q["page"] - 1) * q["per_page"])
    ).all()
    _attach_balances(customers)
    return jsonify({
        "items": CustomerOutSchema(many=True).dump(customers),
        "page": q["page"],
        "per_page": q["per_page"],
        "total": total,
        "pages": -(-total // q["per_page"]),
    })


@customers_bp.post("")
@roles_required(*CUSTOMER_MANAGERS)
def create_customer():
    user = current_user()
    data = parse_body(CustomerCreateSchema())
    customer = Customer(organization_id=user.organization_id, **data)
    db.session.add(customer)
    db.session.flush()
    log_action(
        user,
        "customer_created",
        "customer",
        customer.id,
        after={"name": customer.name, "phone": customer.phone},
    )
    db.session.commit()
    customer.balance = Decimal("0.00")
    return jsonify(CustomerOutSchema().dump(customer)), 201


@customers_bp.get("/<int:customer_id>")
@roles_required(*CUSTOMER_READERS)
def get_customer(customer_id):
    customer = _get_customer(current_user(), customer_id)
    return jsonify(CustomerOutSchema().dump(customer))


@customers_bp.patch("/<int:customer_id>")
@roles_required(*CUSTOMER_MANAGERS)
def update_customer(customer_id):
    user = current_user()
    customer = _get_customer(user, customer_id)
    db.session.refresh(customer, with_for_update=True)
    _attach_balances([customer])
    data = parse_body(CustomerUpdateSchema())
    if "credit_limit" in data and data["credit_limit"] is not None and data["credit_limit"] < customer.balance:
        raise ApiError("Credit limit cannot be lower than the current balance.", 409)

    before = {key: getattr(customer, key) for key in data}
    for key, value in data.items():
        setattr(customer, key, value)
    log_action(
        user,
        "customer_updated",
        "customer",
        customer.id,
        before=before,
        after=data,
    )
    db.session.commit()
    return jsonify(CustomerOutSchema().dump(customer))


@customers_bp.get("/<int:customer_id>/credit-entries")
@roles_required(*CUSTOMER_READERS)
def list_credit_entries(customer_id):
    user = current_user()
    customer = get_in_org_or_404(Customer, customer_id, user, "Customer")
    q = parse_query(PageQuerySchema())
    stmt = (
        select(CreditEntry)
        .where(CreditEntry.customer_id == customer.id)
        .options(selectinload(CreditEntry.created_by))
        .order_by(CreditEntry.created_at.desc(), CreditEntry.id.desc())
    )
    total = db.session.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
    entries = db.session.scalars(
        stmt.limit(q["per_page"]).offset((q["page"] - 1) * q["per_page"])
    ).all()
    return jsonify({
        "items": CreditEntryOutSchema(many=True).dump(entries),
        "page": q["page"],
        "per_page": q["per_page"],
        "total": total,
        "pages": -(-total // q["per_page"]),
    })


@customers_bp.post("/<int:customer_id>/credit-entries")
@roles_required(*CUSTOMER_MANAGERS)
def create_credit_entry(customer_id):
    user = current_user()
    customer = _get_customer(user, customer_id)
    db.session.refresh(customer, with_for_update=True)
    _attach_balances([customer])
    if not customer.is_active:
        raise ApiError("Inactive customers cannot have new credit entries.", 409)
    data = parse_body(CreditEntryCreateSchema())
    amount = data["amount"]
    balance = customer.balance
    if data["direction"] == "payment":
        if amount > balance:
            raise ApiError("Payment cannot exceed the outstanding balance.", 422)
    elif customer.credit_limit is not None and balance + amount > customer.credit_limit:
        raise ApiError("This charge would exceed the customer's credit limit.", 409)

    entry = CreditEntry(
        customer_id=customer.id,
        created_by_id=user.id,
        direction=data["direction"],
        amount=amount,
        reference=data.get("reference"),
        notes=data.get("notes"),
    )
    db.session.add(entry)
    db.session.flush()
    log_action(
        user,
        f"customer_credit_{entry.direction}",
        "credit_entry",
        entry.id,
        after={"customer_id": customer.id, "amount": str(amount), "reference": entry.reference},
    )
    db.session.commit()
    entry.created_by = user
    return jsonify(CreditEntryOutSchema().dump(entry)), 201
