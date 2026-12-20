from marshmallow import Schema, fields, validate

from schemas.common import PageQuerySchema, money_in, money_out


class CustomerOutSchema(Schema):
    id = fields.Int()
    name = fields.String()
    phone = fields.String(allow_none=True)
    email = fields.String(allow_none=True)
    credit_limit = money_out(allow_none=True)
    balance = fields.Method("get_balance")
    is_active = fields.Bool()
    created_at = fields.DateTime()

    def get_balance(self, customer):
        return f"{customer.balance:.2f}"


class CustomerCreateSchema(Schema):
    name = fields.String(required=True, validate=validate.Length(min=1, max=150))
    phone = fields.String(allow_none=True, validate=validate.Length(max=20))
    email = fields.Email(allow_none=True, validate=validate.Length(max=120))
    credit_limit = money_in(allow_none=True)


class CustomerUpdateSchema(Schema):
    name = fields.String(validate=validate.Length(min=1, max=150))
    phone = fields.String(allow_none=True, validate=validate.Length(max=20))
    email = fields.Email(allow_none=True, validate=validate.Length(max=120))
    credit_limit = money_in(allow_none=True)
    is_active = fields.Bool()


class CustomerQuerySchema(PageQuerySchema):
    search = fields.String(validate=validate.Length(max=120))
    active_only = fields.Bool(load_default=True)


class CreditEntryCreateSchema(Schema):
    direction = fields.String(required=True, validate=validate.OneOf(["charge", "payment"]))
    amount = fields.Decimal(places=2, required=True, validate=validate.Range(min=0.01))
    reference = fields.String(allow_none=True, validate=validate.Length(max=100))
    notes = fields.String(allow_none=True, validate=validate.Length(max=255))


class CreditEntryOutSchema(Schema):
    id = fields.Int()
    customer_id = fields.Int()
    direction = fields.String()
    amount = money_out()
    reference = fields.String(allow_none=True)
    notes = fields.String(allow_none=True)
    created_by_id = fields.Int()
    created_by_name = fields.String(attribute="created_by.name")
    created_at = fields.DateTime()