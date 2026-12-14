from marshmallow import EXCLUDE, Schema, fields, validate


class QuerySchema(Schema):
    """Base for query-string schemas: unknown parameters are ignored."""

    class Meta:
        unknown = EXCLUDE


class PageQuerySchema(QuerySchema):
    page = fields.Int(load_default=1, validate=validate.Range(min=1))
    per_page = fields.Int(load_default=25, validate=validate.Range(min=1, max=100))


def money_in(**kwargs):
    return fields.Decimal(places=2, validate=validate.Range(min=0), **kwargs)


def money_out(**kwargs):
    return fields.Decimal(places=2, as_string=True, **kwargs)