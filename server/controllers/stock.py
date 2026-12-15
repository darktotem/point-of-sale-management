"""Stock-in, write-offs, and read views of stock. All changes go through stock_service."""
from flask import Blueprint, jsonify
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from extensions import db
from models import Product, Role, StockBatch, StockMovement
from schemas.stock import (
    BatchOutSchema, BatchQuerySchema, MovementOutSchema, MovementQuerySchema, ReceiveStockSchema,
    StockLevelOutSchema, StockLevelQuerySchema, WriteOffSchema,
)
from services import stock_service
from services.expiry import annotate_tiers, tier_clause
from utils.decorators import current_user, login_required, roles_required
from utils.errors import ApiError
from utils.pagination import page_response
from utils.scope import resolve_branch_id
from utils.validators import parse_body, parse_query

bp = Blueprint("stock", __name__, url_prefix="/api/stock")

STOCK_EDITORS = (Role.GENERAL_MANAGER, Role.STOCK_MANAGER)
STOCK_VIEWERS = (Role.GENERAL_MANAGER, Role.STOCK_MANAGER, Role.SUPERVISOR)


@bp.post("/receive")
@roles_required(*STOCK_EDITORS)
def receive():
    user = current_user()
    data = parse_body(ReceiveStockSchema())
    branch_id = resolve_branch_id(user, data.get("branch_id"), required=True)

    if "product_id" in data:
        product = db.session.get(Product, data["product_id"])
    else:
        product = db.session.scalar(
            select(Product).where(Product.organization_id == user.organization_id, Product.barcode == data["barcode"].strip())
        )
    if product is None or product.organization_id != user.organization_id or not product.is_active:
        raise ApiError("Product not found. Create it first.", 404)

    batch = stock_service.receive_stock(
        user, branch_id, product, data["quantity"], data.get("expiry_date"), data.get("unit_cost")
    )
    db.session.commit()
    annotate_tiers([batch], user.organization)
    return jsonify(BatchOutSchema().dump(batch)), 201


@bp.post("/write-off")
@roles_required(*STOCK_EDITORS)
def write_off():
    user = current_user()
    data = parse_body(WriteOffSchema())

    batch = db.session.get(StockBatch, data["batch_id"])
    if batch is None:
        raise ApiError("Batch not found.", 404)
    resolve_branch_id(user, batch.branch_id)  # branch staff: own branch only

    stock_service.write_off(user, batch, data["quantity"], data["kind"], data.get("reason"))
    db.session.commit()
    annotate_tiers([batch], user.organization)
    return jsonify(BatchOutSchema().dump(batch))


@bp.get("")
@roles_required(*STOCK_VIEWERS)
def stock_levels():
    """Units on hand per product. General manager: all branches, or ?unified=true to combine."""
    user = current_user()
    q = parse_query(StockLevelQuerySchema())
    branch_id = resolve_branch_id(user, q.get("branch_id"))

    group_cols = [Product.id, Product.name, Product.barcode]
    select_cols = [
        Product.id.label("product_id"), Product.name.label("product_name"), Product.barcode.label("barcode"),
        func.sum(StockBatch.quantity).label("quantity"),
    ]
    if not (q["unified"] and branch_id is None):
        group_cols.append(StockBatch.branch_id)
        select_cols.append(StockBatch.branch_id.label("branch_id"))

    stmt = (
        select(*select_cols)
        .join(StockBatch, StockBatch.product_id == Product.id)
        .where(Product.organization_id == user.organization_id, StockBatch.quantity > 0)
        .group_by(*group_cols)
        .order_by(Product.name)
    )
    if branch_id is not None:
        stmt = stmt.where(StockBatch.branch_id == branch_id)

    return jsonify(page_response(stmt, StockLevelOutSchema(), q["page"], q["per_page"], rows=True))


@bp.get("/batches")
@roles_required(*STOCK_VIEWERS)
def list_batches():
    """Batches with expiry tier, soonest expiry first."""
    user = current_user()
    q = parse_query(BatchQuerySchema())
    branch_id = resolve_branch_id(user, q.get("branch_id"))

    stmt = (
        select(StockBatch)
        .join(Product, Product.id == StockBatch.product_id)
        .where(Product.organization_id == user.organization_id)
        .options(selectinload(StockBatch.product))
        .order_by(StockBatch.expiry_date.asc().nulls_last(), StockBatch.id.asc())
    )
    if branch_id is not None:
        stmt = stmt.where(StockBatch.branch_id == branch_id)
    if "product_id" in q:
        stmt = stmt.where(StockBatch.product_id == q["product_id"])
    if not q["include_empty"]:
        stmt = stmt.where(StockBatch.quantity > 0)
    if "tier" in q:
        stmt = stmt.where(tier_clause(q["tier"], user.organization))

    schema = BatchOutSchema()
    page = _page_with_tiers(stmt, schema, q, user)
    return jsonify(page)


@bp.get("/movements")
@roles_required(*STOCK_VIEWERS)
def list_movements():
    """The diary: every change to stock, who made it, and why."""
    user = current_user()
    q = parse_query(MovementQuerySchema())
    branch_id = resolve_branch_id(user, q.get("branch_id"))

    stmt = (
        select(StockMovement)
        .join(Product, Product.id == StockMovement.product_id)
        .where(Product.organization_id == user.organization_id)
        .options(selectinload(StockMovement.product), selectinload(StockMovement.user))
        .order_by(StockMovement.created_at.desc(), StockMovement.id.desc())
    )
    if branch_id is not None:
        stmt = stmt.where(StockMovement.branch_id == branch_id)
    if "product_id" in q:
        stmt = stmt.where(StockMovement.product_id == q["product_id"])
    if "movement_type" in q:
        stmt = stmt.where(StockMovement.movement_type == q["movement_type"])

    return jsonify(page_response(stmt, MovementOutSchema(), q["page"], q["per_page"]))


def _page_with_tiers(stmt, schema, q, user):
    """Like page_response, but sets .tier on each batch before serializing."""
    total = db.session.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
    batches = db.session.scalars(stmt.limit(q["per_page"]).offset((q["page"] - 1) * q["per_page"])).all()
    annotate_tiers(batches, user.organization)
    return {
        "items": schema.dump(batches, many=True),
        "page": q["page"], "per_page": q["per_page"], "total": total,
        "pages": -(-total // q["per_page"]),
    }
