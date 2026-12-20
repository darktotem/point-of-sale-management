from marshmallow import Schema, ValidationError, fields, validate, validates_schema

from schemas.common import PageQuerySchema, money_out


class TransferItemInSchema(Schema):
    batch_id = fields.Int(required=True)
    quantity = fields.Int(required=True, validate=validate.Range(min=1, max=1_000_000))


class TransferCreateSchema(Schema):
    source_branch_id = fields.Int(required=True)
    destination_branch_id = fields.Int(required=True)
    items = fields.List(fields.Nested(TransferItemInSchema), required=True, validate=validate.Length(min=1, max=200))
    notes = fields.String(allow_none=True, validate=validate.Length(max=255))

    @validates_schema
    def distinct_branches(self, data, **kwargs):
        if data.get("source_branch_id") == data.get("destination_branch_id"):
            raise ValidationError("Source and destination branches must be different.")


class TransferQuerySchema(PageQuerySchema):
    branch_id = fields.Int()
    status = fields.String(validate=validate.OneOf(["requested", "dispatched", "received", "cancelled"]))


class TransferItemOutSchema(Schema):
    batch_id = fields.Int()
    product_id = fields.Int()
    product_name = fields.String(attribute="product.name")
    barcode = fields.String(attribute="product.barcode", allow_none=True)
    quantity = fields.Int()
    unit_cost = money_out(allow_none=True)
    expiry_date = fields.Date(allow_none=True)


class TransferOutSchema(Schema):
    id = fields.Int()
    source_branch_id = fields.Int()
    source_branch_name = fields.String(attribute="source_branch.name")
    destination_branch_id = fields.Int()
    destination_branch_name = fields.String(attribute="destination_branch.name")
    status = fields.String()
    notes = fields.String(allow_none=True)
    created_by_id = fields.Int()
    dispatched_by_id = fields.Int(allow_none=True)
    received_by_id = fields.Int(allow_none=True)
    created_at = fields.DateTime()
    dispatched_at = fields.DateTime(allow_none=True)
    received_at = fields.DateTime(allow_none=True)
    items = fields.List(fields.Nested(TransferItemOutSchema))