"""Branch and organization scoping. Every query goes through these helpers."""
from extensions import db
from models import Branch
from utils.errors import ApiError


def resolve_branch_id(user, requested=None, required=False):
    """Which branch should this request act on?

    - Branch staff: always their own branch. Asking for another one is refused.
    - General manager: any branch in the organization, or None = all branches
      (unified view). Pass required=True for writes, which need one branch.
    """
    if not user.sees_all_branches:
        if user.branch_id is None:
            raise ApiError("Your account is not assigned to a branch.", 403)
        if requested is not None and requested != user.branch_id:
            raise ApiError("You can only access your own branch.", 403)
        return user.branch_id

    if requested is None:
        if required:
            raise ApiError("branch_id is required.", 400)
        return None

    branch = db.session.get(Branch, requested)
    if branch is None or branch.organization_id != user.organization_id:
        raise ApiError("Branch not found.", 404)
    return branch.id


def get_in_org_or_404(model, object_id, user, label=None):
    """Fetch a row that has organization_id, hiding other organizations' rows."""
    obj = db.session.get(model, object_id)
    if obj is None or obj.organization_id != user.organization_id:
        raise ApiError(f"{label or model.__name__} not found.", 404)
    return obj