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

bp = Blueprint("products", __name__, url_prefix="/api")

EDITORS = (Role.GENERAL_MANAGER, Role.STOCK_MANAGER)
PRICE_FIELDS = ("price", "cost_price")


# ---------- categories ----------

@bp.get("/categories")
@login_required
def list_categories():
    user = current_user()
    rows = db.session.scalars(
        select(Category).where(Category.organization_id == user.organization_id).order_by(Category.name)
    ).all()
    return jsonify(CategoryOutSchema(many=True).dump(rows))


@bp.post("/categories")
@roles_required(*EDITORS)
def create_category():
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

@bp.get("/products")
@login_required
def list_products():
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


@bp.get("/products/barcode/<code>")
@login_required
def product_by_barcode(code):
    """Scan lookup. Returns name and category so stock-in can auto-fill them."""
    user = current_user()
    product = db.session.scalar(
        select(Product).where(Product.organization_id == user.organization_id, Product.barcode == code.strip())
    )
    if product is None:
        raise ApiError("No product with that barcode.", 404)
    return jsonify(ProductOutSchema().dump(product))


@bp.post("/products")
@roles_required(*EDITORS)
def create_product():
    user = current_user()
    data = parse_body(ProductCreateSchema())
    _require_gm_for_prices(user, data)
    _clean_barcode(data)
    _check_barcode_free(user, data.get("barcode"))
    if data.get("category_id") is not None:
        get_in_org_or_404(Category, data["category_id"], user, "Category")

    product = Product(organization_id=user.organization_id, **data)  # price defaults to 0 until the GM sets it
    db.session.add(product)
    db.session.commit()
    return jsonify(ProductOutSchema().dump(product)), 201


@bp.get("/products/<int:product_id>")
@login_required
def get_product(product_id):
    product = get_in_org_or_404(Product, product_id, current_user(), "Product")
    return jsonify(ProductOutSchema().dump(product))


@bp.patch("/products/<int:product_id>")
@roles_required(*EDITORS)
def update_product(product_id):
    user = current_user()
    product = get_in_org_or_404(Product, product_id, user, "Product")
    data = parse_body(ProductUpdateSchema())
    _require_gm_for_prices(user, data)
    _clean_barcode(data)

    if "barcode" in data and data["barcode"] != product.barcode:
        _check_barcode_free(user, data["barcode"])
    if data.get("category_id") is not None:
        get_in_org_or_404(Category, data["category_id"], user, "Category")
    if "is_active" in data and user.role != Role.GENERAL_MANAGER:
        raise ApiError("Only the general manager can deactivate products.", 403)

    if "price" in data and data["price"] != product.price:
        log_action(user, "price_changed", "product", product.id,
                   before={"price": product.price}, after={"price": data["price"]})

    for key, value in data.items():
        setattr(product, key, value)
    db.session.commit()
    return jsonify(ProductOutSchema().dump(product))


def _require_gm_for_prices(user, data):
    if user.role != Role.GENERAL_MANAGER and any(f in data for f in PRICE_FIELDS):
        raise ApiError("Only the general manager can set prices.", 403)


def _clean_barcode(data):
    if "barcode" in data:
        data["barcode"] = (data["barcode"] or "").strip() or None


def _check_barcode_free(user, barcode):
    if not barcode:
        return
    existing = db.session.scalar(
        select(Product).where(Product.organization_id == user.organization_id, Product.barcode == barcode)
    )
    if existing:
        raise ApiError(f"That barcode already belongs to '{existing.name}'.", 409)
