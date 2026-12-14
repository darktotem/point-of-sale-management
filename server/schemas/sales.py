from marshmallow import Schema, ValidationError, fields, post_load, validate, validates_schema

from models import PaymentMethod, SaleStatus, VoidStatus
from schemas.common import PageQuerySchema, money_out


class SaleItemInSchema(Schema):
    # No price field on purpose: the server always uses Product.price.
    product_id = fields.Int(required=True)
    quantity = fields.Int(required=True, validate=validate.Range(min=1, max=100_000))


class PaymentInSchema(Schema):
    method = fields.String(required=True, validate=validate.OneOf([PaymentMethod.CASH, PaymentMethod.MPESA]))
    amount = fields.Decimal(places=2, required=True, validate=validate.Range(min=0.01))
    mpesa_code = fields.String(validate=validate.Regexp(r"^[A-Za-z0-9]{8,12}$", error="Invalid M-Pesa code."))
    mpesa_phone = fields.String(validate=validate.Length(max=20))

    @validates_schema
    def mpesa_needs_code(self, data, **kwargs):
        if data.get("method") == PaymentMethod.MPESA and not data.get("mpesa_code"):
            raise ValidationError("mpesa_code is required for M-Pesa payments.", "mpesa_code")
        if data.get("method") == PaymentMethod.CASH and data.get("mpesa_code"):
            raise ValidationError("Cash payments cannot have an M-Pesa code.", "mpesa_code")

    @post_load
    def normalise(self, data, **kwargs):
        if "mpesa_code" in data:
            data["mpesa_code"] = data["mpesa_code"].upper()
        return data


class SaleCreateSchema(Schema):
    # UUID made on the till. Retrying the same sale can never double-record it.
    client_sale_id = fields.String(required=True, validate=validate.Length(min=8, max=64))
    branch_id = fields.Int()  # general manager only
    sold_at = fields.DateTime()  # offline sales: when it really happened
    items = fields.List(fields.Nested(SaleItemInSchema), required=True, validate=validate.Length(min=1, max=200))
    payments = fields.List(fields.Nested(PaymentInSchema), required=True, validate=validate.Length(min=1, max=5))


class SaleItemOutSchema(Schema):
    id = fields.Int()
    product_id = fields.Int()
    product_name = fields.String()
    unit_price = money_out()
    quantity = fields.Int()
    line_total = money_out()


class PaymentOutSchema(Schema):
    id = fields.Int()
    method = fields.String()
    amount = money_out()
    status = fields.String()
    mpesa_code = fields.String(allow_none=True)


class SaleOutSchema(Schema):
    id = fields.Int()
    client_sale_id = fields.String()
    branch_id = fields.Int()
    cashier_id = fields.Int()
    cashier_name = fields.String(attribute="cashier.name")
    total = money_out()
    status = fields.String()
    sold_at = fields.DateTime()
    items = fields.List(fields.Nested(SaleItemOutSchema))
    payments = fields.List(fields.Nested(PaymentOutSchema))


class SaleQuerySchema(PageQuerySchema):
    branch_id = fields.Int()
    cashier_id = fields.Int()
    status = fields.String(validate=validate.OneOf([SaleStatus.COMPLETED, SaleStatus.VOID_PENDING, SaleStatus.VOIDED]))
    date_from = fields.Date()
    date_to = fields.Date()


class VoidCreateSchema(Schema):
    reason = fields.String(required=True, validate=validate.Length(min=1, max=255))


class VoidOutSchema(Schema):
    id = fields.Int()
    sale_id = fields.Int()
    requested_by_id = fields.Int()
    approved_by_id = fields.Int(allow_none=True)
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