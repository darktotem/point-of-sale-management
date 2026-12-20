from marshmallow import Schema, fields, validate


class BranchOutSchema(Schema):
    id = fields.Int()
    name = fields.String()
    location = fields.String(allow_none=True)
    is_active = fields.Bool()
    created_at = fields.DateTime()


class BranchCreateSchema(Schema):
    name = fields.String(required=True, validate=validate.Length(min=1, max=150))
    location = fields.String(allow_none=True, validate=validate.Length(max=255))


class BranchUpdateSchema(Schema):
    name = fields.String(validate=validate.Length(min=1, max=150))
    location = fields.String(allow_none=True, validate=validate.Length(max=255))
    is_active = fields.Bool()