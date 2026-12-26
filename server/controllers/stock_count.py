from datetime import datetime, timezone

from flask import Blueprint, jsonify
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from extensions import db
from models import Branch, Product, Role, StockBatch, StockCount, StockCountItem, StockMovement
from schemas.stock_count import (
    CountItemUpdateSchema,
    StartStockCountSchema,
    StockCountOutSchema,
    StockCountQuerySchema,
)
from services import stock_service
from utils.audit import log_action
from utils.decorators import current_user, roles_required
from utils.errors import ApiError
from utils.pagination import page_response
from utils.scope import resolve_branch_id
from utils.validators import parse_body, parse_query

stock_counts_bp = Blueprint("stock_counts", __name__, url_prefix="/api/stock-counts")
COUNT_USERS = (Role.GENERAL_MANAGER, Role.STORE_MANAGER, Role.SUPERVISOR)


def _count_options():
    return (
        selectinload(StockCount.branch),
        selectinload(StockCount.items)
        .selectinload(StockCountItem.batch)
        .selectinload(StockBatch.product),
    )


def _get_count(user, count_id):
    count = db.session.scalar(
        select(StockCount)
        .join(Branch, Branch.id == StockCount.branch_id)
        .where(StockCount.id == count_id, Branch.organization_id == user.organization_id)
        .options(*_count_options())
    )
    if count is None:
        raise ApiError("Stock count not found.", 404)
    resolve_branch_id(user, count.branch_id)
    return count


@stock_counts_bp.post("")
@roles_required(*COUNT_USERS)
def start_stock_count():
    """
    Start a stock count
    ---
    tags:
      - Stock Counts
    security:
      - Bearer: []
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          properties:
            branch_id: {type: integer}
            notes: {type: string}
    responses:
      201:
        description: Stock count started
      409:
        description: Branch is inactive
    """
    user = current_user()
    data = parse_body(StartStockCountSchema())
    branch_id = resolve_branch_id(user, data.get("branch_id"), required=True)
    stock_service.lock_branch(branch_id)
    branch = db.session.get(Branch, branch_id)
    if not branch.is_active:
        raise ApiError("Cannot count stock at an inactive branch.", 409)

    batches = db.session.scalars(
        select(StockBatch)
        .join(StockBatch.product)
        .where(
            StockBatch.branch_id == branch_id,
            Product.organization_id == user.organization_id,
        )
        .order_by(StockBatch.id)
    ).all()
    stock_count = StockCount(
        branch_id=branch_id,
        created_by_id=user.id,
        status="in_progress",
        notes=data.get("notes"),
        items=[
            StockCountItem(batch_id=batch.id, system_quantity=batch.quantity)
            for batch in batches
        ],
    )
    db.session.add(stock_count)
    db.session.flush()
    log_action(
        user,
        "stock_count_started",
        "stock_count",
        stock_count.id,
        after={"batch_count": len(batches)},
        branch_id=branch_id,
    )
    db.session.commit()
    stock_count = _get_count(user, stock_count.id)
    return jsonify(StockCountOutSchema().dump(stock_count)), 201


@stock_counts_bp.get("")
@roles_required(*COUNT_USERS)
def list_stock_counts():
    """
    List stock counts
    ---
    tags:
      - Stock Counts
    security:
      - Bearer: []
    parameters:
      - {name: branch_id, in: query, type: integer, required: false}
      - {name: status, in: query, type: string, required: false}
      - {name: page, in: query, type: integer, required: false, default: 1}
      - {name: per_page, in: query, type: integer, required: false, default: 20}
    responses:
      200:
        description: Paginated stock count list
    """
    user = current_user()
    q = parse_query(StockCountQuerySchema())
    branch_id = resolve_branch_id(user, q.get("branch_id"))
    stmt = (
        select(StockCount)
        .join(Branch, Branch.id == StockCount.branch_id)
        .where(Branch.organization_id == user.organization_id)
        .options(*_count_options())
        .order_by(StockCount.created_at.desc(), StockCount.id.desc())
    )
    if branch_id is not None:
        stmt = stmt.where(StockCount.branch_id == branch_id)
    if "status" in q:
        stmt = stmt.where(StockCount.status == q["status"])
    return jsonify(page_response(stmt, StockCountOutSchema(), q["page"], q["per_page"]))


@stock_counts_bp.get("/<int:count_id>")
@roles_required(*COUNT_USERS)
def get_stock_count(count_id):
    """
    Get a stock count
    ---
    tags:
      - Stock Counts
    security:
      - Bearer: []
    parameters:
      - {name: count_id, in: path, type: integer, required: true}
    responses:
      200:
        description: Stock count found
      404:
        description: Stock count not found
    """
    return jsonify(StockCountOutSchema().dump(_get_count(current_user(), count_id)))


@stock_counts_bp.patch("/<int:count_id>/items/<int:batch_id>")
@roles_required(*COUNT_USERS)
def update_count_item(count_id, batch_id):
    """
    Update a stock count batch item
    ---
    tags:
      - Stock Counts
    security:
      - Bearer: []
    parameters:
      - {name: count_id, in: path, type: integer, required: true}
      - {name: batch_id, in: path, type: integer, required: true}
      - name: body
        in: body
        required: true
        schema:
          type: object
          required: [counted_quantity]
          properties:
            counted_quantity: {type: number}
    responses:
      200:
        description: Count item updated
      404:
        description: Count or batch not found
      409:
        description: Stock count is not in progress
    """
    user = current_user()
    stock_count = _get_count(user, count_id)
    if stock_count.status != "in_progress":
        raise ApiError("Only an in-progress stock count can be edited.", 409)
    item = next((row for row in stock_count.items if row.batch_id == batch_id), None)
    if item is None:
        raise ApiError("Batch is not part of this stock count.", 404)
    data = parse_body(CountItemUpdateSchema())
    before = item.counted_quantity
    item.counted_quantity = data["counted_quantity"]
    log_action(
        user,
        "stock_count_item_updated",
        "stock_count",
        stock_count.id,
        before={"batch_id": batch_id, "counted_quantity": before},
        after={"batch_id": batch_id, "counted_quantity": item.counted_quantity},
        branch_id=stock_count.branch_id,
    )
    db.session.commit()
    return jsonify(StockCountOutSchema().dump(_get_count(user, count_id)))


@stock_counts_bp.post("/<int:count_id>/finalize")
@roles_required(*COUNT_USERS)
def finalize_stock_count(count_id):
    """
    Finalize a stock count
    ---
    tags:
      - Stock Counts
    security:
      - Bearer: []
    parameters:
      - {name: count_id, in: path, type: integer, required: true}
    responses:
      200:
        description: Stock count finalized
      422:
        description: One or more batches are not counted
      409:
        description: Count state or stock changed during the count
    """
    user = current_user()
    stock_count = _get_count(user, count_id)
    if stock_count.status != "in_progress":
        raise ApiError("Only an in-progress stock count can be finalized.", 409)
    if any(item.counted_quantity is None for item in stock_count.items):
        raise ApiError("Every batch must be counted before finalization.", 422)

    stock_service.lock_branch(stock_count.branch_id)
    later_movement = db.session.scalar(
        select(StockMovement.id)
        .where(
            StockMovement.branch_id == stock_count.branch_id,
            StockMovement.created_at > stock_count.created_at,
        )
        .limit(1)
    )
    if later_movement is not None:
        raise ApiError("Stock changed after the count started; cancel and recount.", 409)

    for item in stock_count.items:
        db.session.refresh(item.batch, with_for_update=True)
        if item.batch.quantity != item.system_quantity:
            raise ApiError(
                f"Batch {item.batch_id} changed after the count started; cancel and recount.",
                409,
            )

    for item in stock_count.items:
        stock_service.apply_count(user, item.batch, item.counted_quantity, stock_count.id)
    stock_count.status = "finalized"
    stock_count.finalized_by_id = user.id
    stock_count.finalized_at = datetime.now(timezone.utc)
    log_action(
        user,
        "stock_count_finalized",
        "stock_count",
        stock_count.id,
        after={"item_count": len(stock_count.items)},
        branch_id=stock_count.branch_id,
    )
    db.session.commit()
    return jsonify(StockCountOutSchema().dump(_get_count(user, count_id)))


@stock_counts_bp.post("/<int:count_id>/cancel")
@roles_required(*COUNT_USERS)
def cancel_stock_count(count_id):
    """
    Cancel a stock count
    ---
    tags:
      - Stock Counts
    security:
      - Bearer: []
    parameters:
      - {name: count_id, in: path, type: integer, required: true}
    responses:
      200:
        description: Stock count cancelled
      404:
        description: Stock count not found
      409:
        description: Only in-progress counts can be cancelled
    """
    user = current_user()
    stock_count = _get_count(user, count_id)
    if stock_count.status != "in_progress":
        raise ApiError("Only an in-progress stock count can be cancelled.", 409)
    stock_count.status = "cancelled"
    log_action(user, "stock_count_cancelled", "stock_count", stock_count.id, branch_id=stock_count.branch_id)
    db.session.commit()
    return jsonify(StockCountOutSchema().dump(stock_count))