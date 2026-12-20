from marshmallow import Schema, fields, validate

from schemas.common import PageQuerySchema, money_in, money_out


class OpenShiftSchema(Schema):
    branch_id = fields.Int()
    opening_cash = money_in(required=True)
    notes = fields.String(allow_none=True, validate=validate.Length(max=255))


class CloseShiftSchema(Schema):
    closing_cash = money_in(required=True)
    notes = fields.String(allow_none=True, validate=validate.Length(max=255))


class ShiftQuerySchema(PageQuerySchema):
    branch_id = fields.Int()
    cashier_id = fields.Int()
    status = fields.String(validate=validate.OneOf(["open", "closed"]))


class ShiftOutSchema(Schema):
    id = fields.Int()
    branch_id = fields.Int()
    branch_name = fields.String(attribute="branch.name")
    cashier_id = fields.Int()
    cashier_name = fields.String(attribute="cashier.name")
    opened_at = fields.DateTime()
    closed_at = fields.DateTime(allow_none=True)
    opening_cash = money_out()
    closing_cash = money_out(allow_none=True)
    expected_cash = money_out(allow_none=True)
    difference = money_out(allow_none=True)
    notes = fields.String(allow_none=True)
