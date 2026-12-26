from flask import Blueprint, jsonify

from extensions import db
from models import Role
from schemas.sales import SaleOutSchema
from schemas.sync import SalesSyncSchema
from services import sale_service
from utils.decorators import current_user, roles_required
from utils.errors import ApiError
from utils.validators import parse_body

sync_bp = Blueprint("sync", __name__, url_prefix="/api/sync")
SYNC_USERS = (Role.CASHIER, Role.SUPERVISOR, Role.GENERAL_MANAGER)


@sync_bp.post("/sales")
@roles_required(*SYNC_USERS)
def sync_sales():
    """
    Sync offline sales
    ---
    tags:
      - Sync
    security:
      - Bearer: []
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required: [sales]
          properties:
            sales:
              type: array
              items:
                type: object
    responses:
      200:
        description: Each sale reported as created, duplicate, or rejected
    """
    user = current_user()
    data = parse_body(SalesSyncSchema())
    outcomes = []
    for index, sale_data in enumerate(data["sales"]):
        try:
            sale, created = sale_service.create_sale(user, sale_data)
        except ApiError as error:
            db.session.rollback()
            outcomes.append({
                "index": index,
                "client_sale_id": sale_data["client_sale_id"],
                "status": "rejected",
                "error": error.message,
                "details": error.details,
            })
            continue
        outcomes.append({
            "index": index,
            "client_sale_id": sale.client_sale_id,
            "status": "created" if created else "duplicate",
            "sale": SaleOutSchema().dump(sale),
        })

    return jsonify({"items": outcomes})