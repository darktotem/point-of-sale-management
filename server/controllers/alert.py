from flask import Blueprint

from controllers.report import expiry_alerts as report_expiry_alerts

alerts_bp = Blueprint("alerts", __name__, url_prefix="/api/alerts")


@alerts_bp.get("/expiry")
def expiry_alerts():
    """
    Get expiry alerts
    ---
    tags:
      - Alerts
    security:
      - Bearer: []
    parameters:
      - {name: branch_id, in: query, type: integer, required: false}
      - {name: tier, in: query, type: string, required: false}
      - {name: page, in: query, type: integer, required: false, default: 1}
      - {name: per_page, in: query, type: integer, required: false, default: 20}
    responses:
      200:
        description: Paginated expiry alert batches
    """
    return report_expiry_alerts()