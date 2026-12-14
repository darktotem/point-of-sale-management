import json

from extensions import db
from models import AuditLog


def _jsonable(value):
    if value is None:
        return None
    return json.loads(json.dumps(value, default=str))


def log_action(user, action, entity_type, entity_id=None, before=None, after=None, branch_id=None):
    """Add an audit row to the current transaction. The caller commits, so the
    audit entry and the change it describes succeed or fail together."""
    entry = AuditLog(
        organization_id=user.organization_id,
        branch_id=branch_id if branch_id is not None else user.branch_id,
        user_id=user.id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        before=_jsonable(before),
        after=_jsonable(after),
    )
    db.session.add(entry)
    return entry