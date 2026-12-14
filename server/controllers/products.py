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