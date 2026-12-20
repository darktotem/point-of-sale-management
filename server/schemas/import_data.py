from marshmallow import Schema, fields, validate

from schemas.products import ProductCreateSchema


class ProductImportSchema(Schema):
    items = fields.List(
        fields.Nested(ProductCreateSchema),
        required=True,
        validate=validate.Length(min=1, max=500),
    )
