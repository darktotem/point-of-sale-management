"""The ONLY module that changes stock. Every change writes a StockMovement line.

Functions here never commit. The caller (a controller or sale_service) commits,
so a stock change and the thing that caused it succeed or fail together.
"""
from sqlalchemy import or_, select

from extensions import db
from models import Branch, MovementType, StockBatch, StockMovement
from utils.dates import local_today
from utils.errors import ApiError


def lock_branch(branch_id):
    """Serialize stock mutations for a branch on databases with row locks."""
    branch = db.session.get(Branch, branch_id)
    if branch is None:
        raise ApiError("Branch not found.", 404)
    db.session.refresh(branch, with_for_update=True)


def _movement(user, batch, change, movement_type, reason=None, sale_id=None, void_request_id=None):
    movement = StockMovement(
        branch_id=batch.branch_id,
        product_id=batch.product_id,
        batch_id=batch.id,
        movement_type=movement_type,
        quantity_change=change,
        reason=reason,
        user_id=user.id,
        sale_id=sale_id,
        void_request_id=void_request_id,
    )
    db.session.add(movement)
    return movement


def receive_stock(user, branch_id, product, quantity, expiry_date=None, unit_cost=None):
    """Stock-in: a new delivery becomes a new batch."""
    lock_branch(branch_id)
    if product.track_expiry and expiry_date is None:
        raise ApiError(
            f"'{product.name}' tracks expiry, so an expiry date is required. "
            "(Mark the product as non-expiring if it never expires.)",
            422,
        )

    batch = StockBatch(
        branch_id=branch_id,
        product_id=product.id,
        quantity=quantity,
        initial_quantity=quantity,
        unit_cost=unit_cost,
        expiry_date=expiry_date,
        received_by_id=user.id,
    )
    db.session.add(batch)
    db.session.flush()
    _movement(user, batch, quantity, MovementType.RECEIVED)
    return batch


def write_off(user, batch, quantity, kind, reason=None):
    """Remove stock that is expired or damaged. Recorded, never silent."""
    lock_branch(batch.branch_id)
    db.session.refresh(batch, with_for_update=True)  # lock against a concurrent sale
    if quantity > batch.quantity:
        raise ApiError(f"Only {batch.quantity} left in this batch.", 409)

    batch.quantity -= quantity
    movement_type = (
        MovementType.WRITE_OFF_EXPIRED if kind == "expired" else MovementType.WRITE_OFF_DAMAGED
    )
    _movement(user, batch, -quantity, movement_type, reason=reason)
    return batch


def apply_count(user, batch, counted_quantity, count_id):
    """Reconcile a counted batch and preserve the delta in the stock ledger."""
    lock_branch(batch.branch_id)
    db.session.refresh(batch, with_for_update=True)
    difference = counted_quantity - batch.quantity
    if difference:
        batch.quantity = counted_quantity
        _movement(
            user,
            batch,
            difference,
            MovementType.COUNT_ADJUSTMENT,
            reason=f"Stock count {count_id}",
        )
    return batch


def transfer_out(user, batch, quantity, transfer_id):
    """Move source stock into transit while recording the source-side movement."""
    lock_branch(batch.branch_id)
    db.session.refresh(batch, with_for_update=True)
    if quantity > batch.quantity:
        raise ApiError(f"Only {batch.quantity} units remain in batch {batch.id}.", 409)
    batch.quantity -= quantity
    _movement(user, batch, -quantity, MovementType.TRANSFER_OUT, reason=f"Transfer {transfer_id}")


def transfer_in(user, branch_id, transfer_item):
    """Receive one dispatched transfer line as a new destination batch."""
    lock_branch(branch_id)
    batch = StockBatch(
        branch_id=branch_id,
        product_id=transfer_item.product_id,
        quantity=transfer_item.quantity,
        initial_quantity=transfer_item.quantity,
        unit_cost=transfer_item.unit_cost,
        expiry_date=transfer_item.expiry_date,
        received_by_id=user.id,
    )
    db.session.add(batch)
    db.session.flush()
    _movement(
        user,
        batch,
        transfer_item.quantity,
        MovementType.TRANSFER_IN,
        reason=f"Transfer {transfer_item.transfer_id}",
    )
    return batch


def reverse_sale_item(user, branch_id, product, quantity, sale_id):
    """Return sold units to available stock for an approved sale void."""
    lock_branch(branch_id)
    batches = db.session.scalars(
        select(StockBatch)
        .where(
            StockBatch.branch_id == branch_id,
            StockBatch.product_id == product.id,
        )
        .order_by(StockBatch.expiry_date.asc().nulls_last(), StockBatch.id.asc())
        .with_for_update()
    ).all()
    if not batches:
        raise ApiError("No stock batch is available to return this sale to.", 409)

    batch = batches[-1]
    batch.quantity += quantity
    _movement(user, batch, quantity, MovementType.RETURNED, sale_id=sale_id)


def deduct_fefo(user, branch_id, product, quantity, sale_id):
    """Sell from the batch that expires first (FEFO). Expired batches are skipped,
    so expired stock can never be sold. Raises 409 if there isn't enough."""
    lock_branch(branch_id)
    stmt = (
        select(StockBatch)
        .where(
            StockBatch.branch_id == branch_id,
            StockBatch.product_id == product.id,
            StockBatch.quantity > 0,
            or_(StockBatch.expiry_date.is_(None), StockBatch.expiry_date >= local_today()),
        )
        .order_by(StockBatch.expiry_date.asc().nulls_last(), StockBatch.id.asc())
        .with_for_update()
    )

    batches = db.session.scalars(stmt).all()
    available = sum(batch.quantity for batch in batches)
    if available < quantity:
        raise ApiError(f"Only {available} units are available.", 409)

    remaining = quantity
    for batch in batches:
        take = min(batch.quantity, remaining)
        batch.quantity -= take
        _movement(user, batch, -take, MovementType.SOLD, sale_id=sale_id)
        remaining -= take
        if remaining == 0:
            break