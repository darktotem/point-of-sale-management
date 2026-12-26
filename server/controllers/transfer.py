from datetime import datetime, timezone

from flask import Blueprint, jsonify
from sqlalchemy import select, update
from sqlalchemy.orm import selectinload

from extensions import db
from models import Branch, Product, Role, StockBatch, StockTransfer, StockTransferItem
from schemas.transfer import TransferCreateSchema, TransferOutSchema, TransferQuerySchema
from services import stock_service
from utils.audit import log_action
from utils.decorators import current_user, roles_required
from utils.errors import ApiError
from utils.pagination import page_response
from utils.scope import resolve_branch_id
from utils.validators import parse_body, parse_query

transfers_bp = Blueprint("transfers", __name__, url_prefix="/api/transfers")
TRANSFER_USERS = (Role.GENERAL_MANAGER, Role.STORE_MANAGER)


def _transfer_options():
    return (
        selectinload(StockTransfer.source_branch),
        selectinload(StockTransfer.destination_branch),
        selectinload(StockTransfer.items).selectinload(StockTransferItem.product),
    )


def _get_transfer(user, transfer_id):
    transfer = db.session.scalar(
        select(StockTransfer)
        .where(
            StockTransfer.id == transfer_id,
            StockTransfer.organization_id == user.organization_id,
        )
        .options(*_transfer_options())
        .with_for_update()
    )
    if transfer is None:
        raise ApiError("Stock transfer not found.", 404)
    if not user.sees_all_branches and user.branch_id not in (
        transfer.source_branch_id,
        transfer.destination_branch_id,
    ):
        raise ApiError("Stock transfer not found.", 404)
    return transfer


@transfers_bp.post("")
@roles_required(*TRANSFER_USERS)
def create_transfer():
    """
    Create a stock transfer request
    ---
    tags:
      - Transfers
    security:
      - Bearer: []
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required: [source_branch_id, destination_branch_id, items]
          properties:
            source_branch_id: {type: integer}
            destination_branch_id: {type: integer}
            notes: {type: string}
            items:
              type: array
              items:
                type: object
                required: [batch_id, quantity]
                properties:
                  batch_id: {type: integer}
                  quantity: {type: number}
    responses:
      201:
        description: Transfer requested
      404:
        description: Branch or batch not found
      409:
        description: Invalid stock or inactive branch
    """
    user = current_user()
    data = parse_body(TransferCreateSchema())
    source_id = resolve_branch_id(user, data["source_branch_id"], required=True)
    source = db.session.get(Branch, source_id)
    if not source.is_active:
        raise ApiError("Source branch is inactive.", 409)
    destination = db.session.get(Branch, data["destination_branch_id"])
    if destination is None or destination.organization_id != user.organization_id:
        raise ApiError("Destination branch not found.", 404)
    if not destination.is_active:
        raise ApiError("Destination branch is inactive.", 409)

    item_quantities = {}
    for item in data["items"]:
        if item["batch_id"] in item_quantities:
            raise ApiError("Each stock batch may appear only once in a transfer.", 422)
        item_quantities[item["batch_id"]] = item["quantity"]

    batches = db.session.scalars(
        select(StockBatch)
        .join(StockBatch.product)
        .where(
            StockBatch.id.in_(item_quantities),
            StockBatch.branch_id == source_id,
            Product.organization_id == user.organization_id,
        )
        .with_for_update()
    ).all()
    by_id = {batch.id: batch for batch in batches}
    if set(by_id) != set(item_quantities):
        raise ApiError("One or more batches are not available at the source branch.", 404)
    for batch_id, quantity in item_quantities.items():
        if quantity > by_id[batch_id].quantity:
            raise ApiError(f"Only {by_id[batch_id].quantity} units remain in batch {batch_id}.", 409)

    transfer = StockTransfer(
        organization_id=user.organization_id,
        source_branch_id=source_id,
        destination_branch_id=destination.id,
        created_by_id=user.id,
        status="requested",
        notes=data.get("notes"),
        items=[
            StockTransferItem(
                batch_id=batch_id,
                product_id=by_id[batch_id].product_id,
                quantity=quantity,
                unit_cost=by_id[batch_id].unit_cost,
                expiry_date=by_id[batch_id].expiry_date,
            )
            for batch_id, quantity in item_quantities.items()
        ],
    )
    db.session.add(transfer)
    db.session.flush()
    log_action(
        user,
        "stock_transfer_requested",
        "stock_transfer",
        transfer.id,
        after={"source_branch_id": source_id, "destination_branch_id": destination.id},
        branch_id=source_id,
    )
    db.session.commit()
    return jsonify(TransferOutSchema().dump(_get_transfer(user, transfer.id))), 201


@transfers_bp.get("")
@roles_required(*TRANSFER_USERS)
def list_transfers():
    """
    List stock transfers
    ---
    tags:
      - Transfers
    security:
      - Bearer: []
    parameters:
      - {name: branch_id, in: query, type: integer, required: false}
      - {name: status, in: query, type: string, required: false}
      - {name: page, in: query, type: integer, required: false, default: 1}
      - {name: per_page, in: query, type: integer, required: false, default: 20}
    responses:
      200:
        description: Paginated transfer list
    """
    user = current_user()
    q = parse_query(TransferQuerySchema())
    branch_id = resolve_branch_id(user, q.get("branch_id"))
    stmt = (
        select(StockTransfer)
        .where(StockTransfer.organization_id == user.organization_id)
        .options(*_transfer_options())
        .order_by(StockTransfer.created_at.desc(), StockTransfer.id.desc())
    )
    if branch_id is not None:
        stmt = stmt.where(
            (StockTransfer.source_branch_id == branch_id)
            | (StockTransfer.destination_branch_id == branch_id)
        )
    if "status" in q:
        stmt = stmt.where(StockTransfer.status == q["status"])
    return jsonify(page_response(stmt, TransferOutSchema(), q["page"], q["per_page"]))


@transfers_bp.get("/<int:transfer_id>")
@roles_required(*TRANSFER_USERS)
def get_transfer(transfer_id):
    """
    Get a stock transfer
    ---
    tags:
      - Transfers
    security:
      - Bearer: []
    parameters:
      - {name: transfer_id, in: path, type: integer, required: true}
    responses:
      200:
        description: Transfer found
      404:
        description: Transfer not found
    """
    return jsonify(TransferOutSchema().dump(_get_transfer(current_user(), transfer_id)))


@transfers_bp.post("/<int:transfer_id>/dispatch")
@roles_required(*TRANSFER_USERS)
def dispatch_transfer(transfer_id):
    """
    Dispatch a requested stock transfer
    ---
    tags:
      - Transfers
    security:
      - Bearer: []
    parameters:
      - {name: transfer_id, in: path, type: integer, required: true}
    responses:
      200:
        description: Transfer dispatched
      404:
        description: Transfer not found
      409:
        description: Transfer state or source stock is invalid
    """
    user = current_user()
    transfer = _get_transfer(user, transfer_id)
    if transfer.status != "requested":
        raise ApiError("Only a requested transfer can be dispatched.", 409)
    resolve_branch_id(user, transfer.source_branch_id, required=True)
    source = db.session.get(Branch, transfer.source_branch_id)
    if not source.is_active:
        raise ApiError("Source branch is inactive.", 409)
    dispatched_at = datetime.now(timezone.utc)
    claim = db.session.execute(
        update(StockTransfer)
        .where(
            StockTransfer.id == transfer.id,
            StockTransfer.organization_id == user.organization_id,
            StockTransfer.status == "requested",
        )
        .values(
            status="dispatched",
            dispatched_by_id=user.id,
            dispatched_at=dispatched_at,
        )
        .execution_options(synchronize_session=False)
    )
    if claim.rowcount != 1:
        raise ApiError("Only a requested transfer can be dispatched.", 409)
    transfer.status = "dispatched"
    transfer.dispatched_by_id = user.id
    transfer.dispatched_at = dispatched_at

    for item in transfer.items:
        source_batch = db.session.get(StockBatch, item.batch_id)
        if source_batch is None or source_batch.branch_id != transfer.source_branch_id:
            raise ApiError("A source batch is no longer available.", 409)
        stock_service.transfer_out(user, source_batch, item.quantity, transfer.id)
    log_action(
        user,
        "stock_transfer_dispatched",
        "stock_transfer",
        transfer.id,
        after={"item_count": len(transfer.items)},
        branch_id=transfer.source_branch_id,
    )
    db.session.commit()
    return jsonify(TransferOutSchema().dump(_get_transfer(user, transfer.id)))


@transfers_bp.post("/<int:transfer_id>/receive")
@roles_required(*TRANSFER_USERS)
def receive_transfer(transfer_id):
    """
    Receive a dispatched stock transfer
    ---
    tags:
      - Transfers
    security:
      - Bearer: []
    parameters:
      - {name: transfer_id, in: path, type: integer, required: true}
    responses:
      200:
        description: Transfer received
      404:
        description: Transfer not found
      409:
        description: Transfer state or destination branch is invalid
    """
    user = current_user()
    transfer = _get_transfer(user, transfer_id)
    if transfer.status != "dispatched":
        raise ApiError("Only a dispatched transfer can be received.", 409)
    resolve_branch_id(user, transfer.destination_branch_id, required=True)
    destination = db.session.get(Branch, transfer.destination_branch_id)
    if destination is None or not destination.is_active:
        raise ApiError("Destination branch is inactive.", 409)
    received_at = datetime.now(timezone.utc)
    claim = db.session.execute(
        update(StockTransfer)
        .where(
            StockTransfer.id == transfer.id,
            StockTransfer.organization_id == user.organization_id,
            StockTransfer.status == "dispatched",
        )
        .values(
            status="received",
            received_by_id=user.id,
            received_at=received_at,
        )
        .execution_options(synchronize_session=False)
    )
    if claim.rowcount != 1:
        raise ApiError("Only a dispatched transfer can be received.", 409)
    transfer.status = "received"
    transfer.received_by_id = user.id
    transfer.received_at = received_at

    for item in transfer.items:
        stock_service.transfer_in(user, transfer.destination_branch_id, item)
    log_action(
        user,
        "stock_transfer_received",
        "stock_transfer",
        transfer.id,
        after={"item_count": len(transfer.items)},
        branch_id=transfer.destination_branch_id,
    )
    db.session.commit()
    return jsonify(TransferOutSchema().dump(_get_transfer(user, transfer.id)))


@transfers_bp.post("/<int:transfer_id>/cancel")
@roles_required(*TRANSFER_USERS)
def cancel_transfer(transfer_id):
    """
    Cancel a requested stock transfer
    ---
    tags:
      - Transfers
    security:
      - Bearer: []
    parameters:
      - {name: transfer_id, in: path, type: integer, required: true}
    responses:
      200:
        description: Transfer cancelled
      404:
        description: Transfer not found
      409:
        description: Only requested transfers can be cancelled
    """
    user = current_user()
    transfer = _get_transfer(user, transfer_id)
    if transfer.status != "requested":
        raise ApiError("Only a requested transfer can be cancelled.", 409)
    resolve_branch_id(user, transfer.source_branch_id, required=True)
    claim = db.session.execute(
        update(StockTransfer)
        .where(
            StockTransfer.id == transfer.id,
            StockTransfer.organization_id == user.organization_id,
            StockTransfer.status == "requested",
        )
        .values(status="cancelled")
        .execution_options(synchronize_session=False)
    )
    if claim.rowcount != 1:
        raise ApiError("Only a requested transfer can be cancelled.", 409)
    transfer.status = "cancelled"
    log_action(user, "stock_transfer_cancelled", "stock_transfer", transfer.id, branch_id=transfer.source_branch_id)
    db.session.commit()
    return jsonify(TransferOutSchema().dump(transfer))