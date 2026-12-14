from sqlalchemy import func, select

from extensions import db


def page_response(stmt, schema, page, per_page, rows=False):
    """Run a SELECT with paging and serialize it.

    rows=False: stmt selects one ORM entity.
    rows=True:  stmt selects labelled columns (grouped/aggregate queries).
    """
    total = db.session.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
    paged = stmt.limit(per_page).offset((page - 1) * per_page)

    if rows:
        items = [dict(r._mapping) for r in db.session.execute(paged).all()]
    else:
        items = db.session.scalars(paged).all()

    return {
        "items": schema.dump(items, many=True),
        "page": page,
        "per_page": per_page,
        "total": total,
        "pages": -(-total // per_page),
    }