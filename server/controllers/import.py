from flask import Blueprint, jsonify

from extensions import db
from models import Product, Role
from schemas.import_data import ProductImportSchema
from schemas.products import ProductOutSchema
from utils.audit import log_action
from utils.decorators import current_user, roles_required
from utils.errors import ApiError
from utils.validators import parse_body
from controllers.products import _validate_product_input

imports_bp = Blueprint("imports", __name__, url_prefix="/api/import")
IMPORT_USERS = (Role.GENERAL_MANAGER, Role.STORE_MANAGER)


@imports_bp.post("/products")
@roles_required(*IMPORT_USERS)
def import_products():
    """
    Import products
    ---
    tags:
      - Import
    security:
      - Bearer: []
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required: [items]
          properties:
            items:
              type: array
              items:
                type: object
    responses:
      201:
        description: Products imported
      422:
        description: Duplicate barcode or invalid product data
    """
    user = current_user()
    data = parse_body(ProductImportSchema())
    barcodes = [item["barcode"] for item in data["items"] if item.get("barcode")]
    if len(barcodes) != len(set(barcodes)):
        raise ApiError("Each barcode may appear only once in an import.", 422)

    products = []
    for item in data["items"]:
        _validate_product_input(user, item)
        products.append(Product(organization_id=user.organization_id, **item))

    db.session.add_all(products)
    db.session.flush()
    log_action(
        user,
        "products_imported",
        "product_import",
        after={"count": len(products)},
    )
    db.session.commit()
    return jsonify({
        "created": len(products),
        "items": ProductOutSchema(many=True).dump(products),
    }), 201