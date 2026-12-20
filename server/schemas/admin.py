from marshmallow import Schema, fields, validate

from models import Role
from schemas.common import PageQuerySchema


class UserOutSchema(Schema):
    id = fields.Int()
    organization_id = fields.Int()
    name = fields.String()
    email = fields.String()
    phone = fields.String(allow_none=True)
    role = fields.String()
    branch_id = fields.Int(allow_none=True)
    branch_name = fields.String(attribute="branch.name", allow_none=True)
    is_active = fields.Bool()
    has_totp = fields.Method("get_has_totp")

    def get_has_totp(self, obj):
        return bool(obj.totp_secret)


class UserCreateSchema(Schema):
    name = fields.String(required=True, validate=validate.Length(min=1, max=120))
    email = fields.Email(required=True, validate=validate.Length(max=120))
    phone = fields.String(allow_none=True, validate=validate.Length(max=20))
    password = fields.String(required=True, validate=validate.Length(min=8, max=128))
    role = fields.String(required=True, validate=validate.OneOf(Role.ALL))
    branch_id = fields.Int(allow_none=True)


class UserUpdateSchema(Schema):
    name = fields.String(validate=validate.Length(min=1, max=120))
    phone = fields.String(allow_none=True, validate=validate.Length(max=20))
    password = fields.String(validate=validate.Length(min=8, max=128))
    role = fields.String(validate=validate.OneOf(Role.ALL))
    branch_id = fields.Int(allow_none=True)
    is_active = fields.Bool()


class UserQuerySchema(PageQuerySchema):
    role = fields.String(validate=validate.OneOf(Role.ALL))
    branch_id = fields.Int()
