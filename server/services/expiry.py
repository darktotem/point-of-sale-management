"""Green / yellow / orange / red. Computed from the expiry date, never stored.

Thresholds live on the Organization (expiry_yellow_days, expiry_orange_days),
so a shop selling mostly bread and milk can set tighter numbers.
"""
from datetime import timedelta

from sqlalchemy import and_

from models import StockBatch
from utils.dates import local_today


def annotate_tiers(batches, org):
    """Attach .tier to each batch so schemas can serialize it."""
    for batch in batches:
        batch.tier = batch.expiry_tier(org.expiry_yellow_days, org.expiry_orange_days)
    return batches


def tier_clause(tier, org):
    """SQL condition matching batches in one tier (for filtering and counting)."""
    today = local_today()
    orange_end = today + timedelta(days=org.expiry_orange_days)
    yellow_end = today + timedelta(days=org.expiry_yellow_days)
    col = StockBatch.expiry_date

    if tier == "red":
        return col < today
    if tier == "orange":
        return and_(col >= today, col <= orange_end)
    if tier == "yellow":
        return and_(col > orange_end, col <= yellow_end)
    if tier == "green":
        return col > yellow_end
    if tier == "none":
        return col.is_(None)
    raise ValueError(f"Unknown tier: {tier}")


def alert_clause(org):
    """Everything that needs attention: yellow, orange and red."""
    yellow_end = local_today() + timedelta(days=org.expiry_yellow_days)
    return and_(StockBatch.expiry_date.isnot(None), StockBatch.expiry_date <= yellow_end)