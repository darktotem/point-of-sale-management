from marshmallow import Schema, fields, validate

from models import VoidStatus
from schemas.common import PageQuerySchema, money_out


class VoidCreateSchema(Schema):
    reason = fields.String(required=True, validate=validate.Length(min=1, max=255))


class VoidOutSchema(Schema):
    id = fields.Int()
    sale_id = fields.Int()
    sale_total = money_out(attribute="sale.total")
    requested_by_id = fields.Int()
    requested_by_name = fields.String(attribute="requested_by.name")
    approved_by_id = fields.Int(allow_none=True)
    approved_by_name = fields.String(attribute="approved_by.name", allow_none=True)
    reason = fields.String()
    status = fields.String()
    approval_method = fields.String(allow_none=True)
    resolved_at = fields.DateTime(allow_none=True)
    created_at = fields.DateTime()


class VoidQuerySchema(PageQuerySchema):
    branch_id = fields.Int()
    status = fields.String(validate=validate.OneOf([VoidStatus.PENDING, VoidStatus.APPROVED, VoidStatus.REJECTED]))


class VoidTotpSchema(Schema):
    code = fields.String(required=True, validate=validate.Regexp(r"^\d{6}$", error="TOTP code must be 6 digits."))