from flask import request

from utils.errors import ApiError


def parse_body(schema):
    """Validate the JSON body. Unknown fields are rejected (catches typos and
    attempts to send fields the client must not control, like a price)."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ApiError("Request body must be a JSON object.", 400)
    return schema.load(payload)


def parse_query(schema):
    """Validate query-string parameters. Unknown ones are ignored."""
    return schema.load(request.args.to_dict())