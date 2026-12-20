from marshmallow import Schema, fields, validate

from schemas.common import PageQuerySchema


class StartStockCountSchema(Schema):
    branch_id = fields.Int()
    notes = fields.String(allow_none=True, validate=validate.Length(max=255))


class CountItemUpdateSchema(Schema):
    counted_quantity = fields.Int(required=True, validate=validate.Range(min=0, max=1_000_000))


class StockCountQuerySchema(PageQuerySchema):
    branch_id = fields.Int()
    status = fields.String(validate=validate.OneOf(["in_progress", "finalized", "cancelled"]))


class StockCountItemOutSchema(Schema):
    batch_id = fields.Int()
    product_id = fields.Int(attribute="batch.product_id")
    product_name = fields.String(attribute="batch.product.name")
    expiry_date = fields.Date(attribute="batch.expiry_date", allow_none=True)
    system_quantity = fields.Int()
    counted_quantity = fields.Int(allow_none=True)


class StockCountOutSchema(Schema):
    id = fields.Int()
    branch_id = fields.Int()
    branch_name = fields.String(attribute="branch.name")
    status = fields.String()
    notes = fields.String(allow_none=True)
    created_by_id = fields.Int()
    finalized_by_id = fields.Int(allow_none=True)
    created_at = fields.DateTime()
    finalized_at = fields.DateTime(allow_none=True)
    items = fields.List(fields.Nested(StockCountItemOutSchema))
