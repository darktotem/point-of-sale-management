from marshmallow import Schema, fields, validate

from schemas.common import PageQuerySchema, money_in, money_out


class CategoryOutSchema(Schema):
    id = fields.Int()
    name = fields.String()
    parent_id = fields.Int(allow_none=True)


class CategoryCreateSchema(Schema):
    name = fields.String(required=True, validate=validate.Length(min=1, max=100))
    parent_id = fields.Int(allow_none=True)


class ProductOutSchema(Schema):
    id = fields.Int()
    name = fields.String()
    barcode = fields.String(allow_none=True)
    category_id = fields.Int(allow_none=True)
    category_name = fields.String(attribute="category.name")
    price = money_out()
    cost_price = money_out(allow_none=True)
    track_expiry = fields.Bool()
    is_active = fields.Bool()


class ProductCreateSchema(Schema):
    name = fields.String(required=True, validate=validate.Length(min=1, max=200))
    barcode = fields.String(allow_none=True, validate=validate.Length(max=64))
    category_id = fields.Int(allow_none=True)
    track_expiry = fields.Bool()
    # Prices: general manager only (checked in the controller).
    price = money_in()
    cost_price = money_in(allow_none=True)


class ProductUpdateSchema(ProductCreateSchema):
    name = fields.String(validate=validate.Length(min=1, max=200))
    is_active = fields.Bool()


class ProductQuerySchema(PageQuerySchema):
    search = fields.String()
    category_id = fields.Int()
    active_only = fields.Bool(load_default=True)