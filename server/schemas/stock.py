from marshmallow import Schema, ValidationError, fields, validate, validates, validates_schema

from models import MovementType
from schemas.common import PageQuerySchema, money_in, money_out
from utils.dates import local_today

TIERS = ("green", "yellow", "orange", "red", "none")


class ReceiveStockSchema(Schema):
    """Stock-in. Identify the product by id or by barcode."""

    product_id = fields.Int()
    barcode = fields.String(validate=validate.Length(min=1, max=64))
    branch_id = fields.Int()  # general manager only; branch staff use their own
    quantity = fields.Int(required=True, validate=validate.Range(min=1, max=1_000_000))
    expiry_date = fields.Date(allow_none=True)
    unit_cost = money_in(allow_none=True)

    @validates("expiry_date")
    def expiry_not_in_past(self, value, **kwargs):
        if value is not None and value < local_today():
            raise ValidationError("Expiry date is already in the past. Check the date.")

    @validates_schema
    def need_product(self, data, **kwargs):
        if "product_id" not in data and "barcode" not in data:
            raise ValidationError("Provide product_id or barcode.", "product_id")


class WriteOffSchema(Schema):
    batch_id = fields.Int(required=True)
    quantity = fields.Int(required=True, validate=validate.Range(min=1))
    kind = fields.String(required=True, validate=validate.OneOf(["expired", "damaged"]))
    reason = fields.String(required=True, validate=validate.Length(max=255))


class UpdateBatchExpirySchema(Schema):
    expiry_date = fields.Date(required=True)


class BatchOutSchema(Schema):
    id = fields.Int()
    branch_id = fields.Int()
    product_id = fields.Int()
    product_name = fields.String(attribute="product.name")
    barcode = fields.String(attribute="product.barcode")
    quantity = fields.Int()
    initial_quantity = fields.Int()
    unit_cost = money_out(allow_none=True)
    expiry_date = fields.Date(allow_none=True)
    days_to_expiry = fields.Int(allow_none=True)
    tier = fields.String()  # set by expiry_service.annotate_tiers
    created_at = fields.DateTime()


class MovementOutSchema(Schema):
    id = fields.Int()
    branch_id = fields.Int()
    product_id = fields.Int()
    product_name = fields.String(attribute="product.name")
    batch_id = fields.Int(allow_none=True)
    movement_type = fields.String()
    quantity_change = fields.Int()
    reason = fields.String(allow_none=True)
    user_id = fields.Int()
    user_name = fields.String(attribute="user.name")
    sale_id = fields.Int(allow_none=True)
    created_at = fields.DateTime()


class StockLevelOutSchema(Schema):
    product_id = fields.Int()
    product_name = fields.String()
    barcode = fields.String(allow_none=True)
    branch_id = fields.Int()
    quantity = fields.Int()


class StockLevelQuerySchema(PageQuerySchema):
    branch_id = fields.Int()
    unified = fields.Bool(load_default=False)  # general manager: combine branches


class BatchQuerySchema(PageQuerySchema):
    branch_id = fields.Int()
    product_id = fields.Int()
    tier = fields.String(validate=validate.OneOf(TIERS))
    include_empty = fields.Bool(load_default=False)


class MovementQuerySchema(PageQuerySchema):
    branch_id = fields.Int()
    product_id = fields.Int()
    movement_type = fields.String(validate=validate.Length(min=1, max=30))
