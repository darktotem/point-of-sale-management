from marshmallow import Schema, fields, validate

from schemas.sales import SaleCreateSchema


class SalesSyncSchema(Schema):
    sales = fields.List(
        fields.Nested(SaleCreateSchema),
        required=True,
        validate=validate.Length(min=1, max=50),
    )
