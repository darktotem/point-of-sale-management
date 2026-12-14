from marshmallow import fields, validate

from schemas.common import PageQuerySchema, QuerySchema


class ReportQuerySchema(QuerySchema):
    branch_id = fields.Int()
    date_from = fields.Date()  # defaults to today (local time)
    date_to = fields.Date()


class AlertQuerySchema(PageQuerySchema):
    branch_id = fields.Int()
    tier = fields.String(validate=validate.OneOf(["yellow", "orange", "red"]))