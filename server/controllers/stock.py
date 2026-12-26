"""Stock-in, write-offs, and read views of stock. All changes go through stock_service."""
from flask import Blueprint, jsonify
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from extensions import db
from models import Branch, Product, Role, StockBatch, StockMovement
from schemas.stock import (
    BatchOutSchema, BatchQuerySchema, MovementOutSchema, MovementQuerySchema, ReceiveStockSchema,
    StockLevelOutSchema, StockLevelQuerySchema, UpdateBatchExpirySchema, WriteOffSchema,
)
from services import stock_service
from services.expiry import annotate_tiers, tier_clause
from utils.audit import log_action
from utils.decorators import current_user, roles_required
from utils.errors import ApiError
from utils.pagination import page_response
from utils.scope import resolve_branch_id
from utils.validators import parse_body, parse_query

stock_bp = Blueprint("stock", __name__, url_prefix="/api/stock")

STOCK_EDITORS = (Role.GENERAL_MANAGER, Role.STORE_MANAGER)
STOCK_VIEWERS = (Role.GENERAL_MANAGER, Role.STORE_MANAGER, Role.SUPERVISOR)


@stock_bp.post("/receive")
@roles_required(*STOCK_EDITORS)
def receive():
    """
    Receive stock into a branch
    ---
    tags:
      - Stock
    security:
      - Bearer: []
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required: [quantity]
          properties:
            product_id: {type: integer}
            barcode: {type: string}
            quantity: {type: number}
            branch_id: {type: integer}
            expiry_date: {type: string, format: date}
            unit_cost: {type: number}
    responses:
      201:
        description: Stock received
      404:
        description: Product or branch not found
    """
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


@stock_bp.post("/write-off")
@roles_required(*STOCK_EDITORS)
def write_off():
    """
    Write off stock quantity
    ---
    tags:
      - Stock
    security:
      - Bearer: []
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required: [batch_id, quantity, kind]
          properties:
            batch_id: {type: integer}
            quantity: {type: number}
            kind: {type: string}
            reason: {type: string}
    responses:
      200:
        description: Stock written off
      404:
        description: Batch not found
    """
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


@stock_bp.patch("/batches/<int:batch_id>/expiry-date")
@roles_required(Role.GENERAL_MANAGER)
def update_batch_expiry(batch_id):
    """
    Update a stock batch expiry date
    ---
    tags:
      - Stock
    security:
      - Bearer: []
    parameters:
      - {name: batch_id, in: path, type: integer, required: true}
      - name: body
        in: body
        required: true
        schema:
          type: object
          required: [expiry_date]
          properties:
            expiry_date: {type: string, format: date}
    responses:
      200:
        description: Expiry date updated
      404:
        description: Batch not found
    """
    user = current_user()
    data = parse_body(UpdateBatchExpirySchema())
    batch = db.session.scalar(
        select(StockBatch)
        .join(Product, Product.id == StockBatch.product_id)
        .join(Branch, Branch.id == StockBatch.branch_id)
        .where(
            StockBatch.id == batch_id,
            Product.organization_id == user.organization_id,
            Branch.organization_id == user.organization_id,
        )
        .options(selectinload(StockBatch.product))
        .with_for_update()
    )
    if batch is None:
        raise ApiError("Batch not found.", 404)

    previous_expiry = batch.expiry_date
    batch.expiry_date = data["expiry_date"]
    log_action(
        user,
        "stock_batch_expiry_updated",
        "stock_batch",
        batch.id,
        before={"expiry_date": previous_expiry.isoformat() if previous_expiry else None},
        after={"expiry_date": batch.expiry_date.isoformat()},
        branch_id=batch.branch_id,
    )
    db.session.commit()
    annotate_tiers([batch], user.organization)
    return jsonify(BatchOutSchema().dump(batch))


@stock_bp.get("")
@roles_required(*STOCK_VIEWERS)
def stock_levels():
    """
    List current stock levels
    ---
    tags:
      - Stock
    security:
      - Bearer: []
    parameters:
      - {name: branch_id, in: query, type: integer, required: false}
      - {name: unified, in: query, type: boolean, required: false, default: false}
      - {name: page, in: query, type: integer, required: false, default: 1}
      - {name: per_page, in: query, type: integer, required: false, default: 20}
    responses:
      200:
        description: Paginated stock levels
    """
    user = current_user()
    q = parse_query(StockLevelQuerySchema())
    branch_id = resolve_branch_id(user, q.get("branch_id"))

    group_cols = [Product.id, Product.name, Product.barcode]
    select_cols = [
        Product.id.label("product_id"), Product.name.label("product_name"), Product.barcode.label("barcode"),
        func.sum(StockBatch.quantity).label("quantity"),
    ]
    if not (q["unified"] and branch_id is None):
        select_cols.append(StockBatch.branch_id.label("branch_id"))
        group_cols.append(StockBatch.branch_id)

    stmt = (
        select(*select_cols)
        .join(StockBatch, StockBatch.product_id == Product.id)
        .join(Branch, Branch.id == StockBatch.branch_id)
        .where(Branch.organization_id == user.organization_id)
        .group_by(*group_cols)
        .order_by(Product.name)
    )
    if branch_id is not None:
        stmt = stmt.where(StockBatch.branch_id == branch_id)

    return jsonify(page_response(stmt, StockLevelOutSchema(), q["page"], q["per_page"], rows=True))


@stock_bp.get("/batches")
@roles_required(*STOCK_VIEWERS)
def list_batches():
    """
    List stock batches
    ---
    tags:
      - Stock
    security:
      - Bearer: []
    parameters:
      - {name: branch_id, in: query, type: integer, required: false}
      - {name: product_id, in: query, type: integer, required: false}
      - {name: include_empty, in: query, type: boolean, required: false, default: false}
      - {name: tier, in: query, type: string, required: false}
      - {name: page, in: query, type: integer, required: false, default: 1}
      - {name: per_page, in: query, type: integer, required: false, default: 20}
    responses:
      200:
        description: Paginated stock batches
    """
    user = current_user()
    q = parse_query(BatchQuerySchema())
    branch_id = resolve_branch_id(user, q.get("branch_id"))

    stmt = (
        select(StockBatch)
        .join(Branch, Branch.id == StockBatch.branch_id)
        .join(Product, Product.id == StockBatch.product_id)
        .where(Branch.organization_id == user.organization_id)
        .options(selectinload(StockBatch.product), selectinload(StockBatch.branch))
        .order_by(StockBatch.expiry_date.asc().nulls_last(), StockBatch.id.desc())
    )
    if branch_id is not None:
        stmt = stmt.where(StockBatch.branch_id == branch_id)
    if "product_id" in q:
        stmt = stmt.where(StockBatch.product_id == q["product_id"])
    if not q["include_empty"]:
        stmt = stmt.where(StockBatch.quantity > 0)
    if "tier" in q:
        stmt = stmt.where(tier_clause(q["tier"], user.organization))

    total = db.session.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
    rows = db.session.scalars(
        stmt.limit(q["per_page"]).offset((q["page"] - 1) * q["per_page"])
    ).all()
    annotate_tiers(rows, user.organization)
    return jsonify({
        "items": BatchOutSchema(many=True).dump(rows),
        "page": q["page"],
        "per_page": q["per_page"],
        "total": total,
        "pages": -(-total // q["per_page"]),
    })


@stock_bp.get("/movements")
@roles_required(*STOCK_VIEWERS)
def list_movements():
    """
    List stock movements
    ---
    tags:
      - Stock
    security:
      - Bearer: []
    parameters:
      - {name: branch_id, in: query, type: integer, required: false}
      - {name: product_id, in: query, type: integer, required: false}
      - {name: kind, in: query, type: string, required: false}
      - {name: date_from, in: query, type: string, format: date, required: false}
      - {name: date_to, in: query, type: string, format: date, required: false}
      - {name: page, in: query, type: integer, required: false, default: 1}
      - {name: per_page, in: query, type: integer, required: false, default: 20}
    responses:
      200:
        description: Paginated stock movements
    """
    user = current_user()
    q = parse_query(MovementQuerySchema())
    branch_id = resolve_branch_id(user, q.get("branch_id"))

    stmt = (
        select(StockMovement)
        .join(Branch, Branch.id == StockMovement.branch_id)
        .where(Branch.organization_id == user.organization_id)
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