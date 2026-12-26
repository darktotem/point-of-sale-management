"""Products and categories. Stock managers add products; only the general manager sets prices."""
from flask import Blueprint, jsonify
from sqlalchemy import or_, select
from sqlalchemy.orm import selectinload

from extensions import db
from models import Category, Product, Role
from schemas.products import (
    CategoryCreateSchema, CategoryOutSchema, ProductCreateSchema, ProductOutSchema,
    ProductQuerySchema, ProductUpdateSchema,
)
from utils.audit import log_action
from utils.decorators import current_user, login_required, roles_required
from utils.errors import ApiError
from utils.pagination import page_response
from utils.scope import get_in_org_or_404
from utils.validators import parse_body, parse_query

products_bp = Blueprint("products", __name__, url_prefix="/api")

EDITORS = (Role.GENERAL_MANAGER, Role.STORE_MANAGER)
PRICE_FIELDS = ("price", "cost_price")


# ---------- categories ----------

@products_bp.get("/categories")
@login_required
def list_categories():
    """
    List product categories
    ---
    tags:
      - Products
    security:
      - Bearer: []
    responses:
      200:
        description: Category list
      401:
        description: Authentication required
    """
    user = current_user()
    rows = db.session.scalars(
        select(Category).where(Category.organization_id == user.organization_id).order_by(Category.name)
    ).all()
    return jsonify(CategoryOutSchema(many=True).dump(rows))


@products_bp.post("/categories")
@roles_required(*EDITORS)
def create_category():
    """
    Create a product category
    ---
    tags:
      - Products
    security:
      - Bearer: []
    parameters:
      - name: body
        in: body
        required: true
        schema:
          type: object
          required: [name]
          properties:
            name: {type: string}
            parent_id: {type: integer}
    responses:
      201:
        description: Category created
      409:
        description: Category already exists
    """
    user = current_user()
    data = parse_body(CategoryCreateSchema())
    parent_id = data.get("parent_id")
    if parent_id is not None:
        get_in_org_or_404(Category, parent_id, user, "Parent category")

    duplicate = db.session.scalar(
        select(Category.id).where(
            Category.organization_id == user.organization_id,
            Category.parent_id.is_(None) if parent_id is None else Category.parent_id == parent_id,
            db.func.lower(Category.name) == data["name"].lower(),
        )
    )
    if duplicate:
        raise ApiError("That category already exists.", 409)

    category = Category(organization_id=user.organization_id, name=data["name"], parent_id=parent_id)
    db.session.add(category)
    db.session.commit()
    return jsonify(CategoryOutSchema().dump(category)), 201


# ---------- products ----------

@products_bp.get("/products")
@login_required
def list_products():
    """
    List products
    ---
    tags:
      - Products
    security:
      - Bearer: []
    parameters:
      - {name: active_only, in: query, type: boolean, required: false, default: true}
      - {name: category_id, in: query, type: integer, required: false}
      - {name: search, in: query, type: string, required: false}
      - {name: page, in: query, type: integer, required: false, default: 1}
      - {name: per_page, in: query, type: integer, required: false, default: 20}
    responses:
      200:
        description: Paginated product list
    """
    user = current_user()
    q = parse_query(ProductQuerySchema())

    stmt = (
        select(Product)
        .where(Product.organization_id == user.organization_id)
        .options(selectinload(Product.category))
        .order_by(Product.name)
    )
    if q["active_only"]:
        stmt = stmt.where(Product.is_active.is_(True))
    if "category_id" in q:
        stmt = stmt.where(Product.category_id == q["category_id"])
    if q.get("search"):
        stmt = stmt.where(or_(Product.name.ilike(f"%{q['search']}%"), Product.barcode == q["search"]))

    return jsonify(page_response(stmt, ProductOutSchema(), q["page"], q["per_page"]))


@products_bp.get("/products/barcode/<code>")
@login_required
def product_by_barcode(code):
    """
    Look up a product by barcode
    ---
    tags:
      - Products
    security:
      - Bearer: []
    parameters:
      - {name: code, in: path, type: string, required: true}
    responses:
      200:
        description: Product found
      404:
        description: Product not found
    """
    user = current_user()
    product = db.session.scalar(
        select(Product).where(
            Product.organization_id == user.organization_id,
            Product.barcode == code,
            Product.is_active.is_(True),
        )
    )
    if product is None:
        raise ApiError("Product not found.", 404)
    return jsonify(ProductOutSchema().dump(product))


@products_bp.get("/products/<int:product_id>")
@login_required
def get_product(product_id):
    """
    Get a product
    ---
    tags:
      - Products
    security:
      - Bearer: []
    parameters:
      - {name: product_id, in: path, type: integer, required: true}
    responses:
      200:
        description: Product found
      404:
        description: Product not found
    """
    product = _get_product(current_user(), product_id)
    return jsonify(ProductOutSchema().dump(product))


@products_bp.post("/products")
@roles_required(*EDITORS)
def create_product():
    user = current_user()
    data = parse_body(ProductCreateSchema())
    _validate_product_input(user, data)
    product = Product(organization_id=user.organization_id, **data)
    db.session.add(product)
    db.session.flush()
    log_action(
        user,
        "product_created",
        "product",
        product.id,
        after={"name": product.name, "barcode": product.barcode},
    )
    db.session.commit()
    return jsonify(ProductOutSchema().dump(product)), 201


@products_bp.patch("/products/<int:product_id>")
@roles_required(*EDITORS)
def update_product(product_id):
    user = current_user()
    product = _get_product(user, product_id)
    data = parse_body(ProductUpdateSchema())
    _validate_product_input(user, data, product.id)

    before = {key: getattr(product, key) for key in data}
    for key, value in data.items():
        setattr(product, key, value)
    log_action(
        user,
        "product_updated",
        "product",
        product.id,
        before=before,
        after=data,
    )
    db.session.commit()
    return jsonify(ProductOutSchema().dump(product))


def _get_product(user, product_id):
    product = db.session.scalar(
        select(Product)
        .where(Product.id == product_id, Product.organization_id == user.organization_id)
        .options(selectinload(Product.category))
    )
    if product is None:
        raise ApiError("Product not found.", 404)
    return product


def _validate_product_input(user, data, product_id=None):
    if user.role != Role.GENERAL_MANAGER and any(key in data for key in PRICE_FIELDS):
        raise ApiError("Only the general manager can change product prices.", 403)

    if data.get("category_id") is not None:
        get_in_org_or_404(Category, data["category_id"], user, "Category")

    barcode = data.get("barcode")
    if barcode:
        filters = [
            Product.organization_id == user.organization_id,
            Product.barcode == barcode,
        ]
        if product_id is not None:
            filters.append(Product.id != product_id)
        duplicate = db.session.scalar(select(Product.id).where(*filters))
        if duplicate is not None:
            raise ApiError("A product with that barcode already exists.", 409)
