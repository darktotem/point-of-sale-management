from flask import Blueprint

from controllers.report import expiry_alerts as report_expiry_alerts

alerts_bp = Blueprint("alerts", __name__, url_prefix="/api/alerts")


@alerts_bp.get("/expiry")
def expiry_alerts():
    return report_expiry_alerts()