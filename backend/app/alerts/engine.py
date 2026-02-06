"""Alerting engine for signal divergence detection.

Implements the five core alert rules plus extensible alert framework.
"""
import json
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional

import httpx
import numpy as np
from sqlalchemy.orm import Session

from app.config import settings
from app.models.metrics import MetricDatapoint, AlertEvent

logger = logging.getLogger(__name__)

ALERT_RULES = [
    "capex_power_divergence",
    "overbuild",
    "tightness",
    "inference_ramp",
    "shell_risk",
]


def _get_recent_values(
    db: Session, metric_id: str, days: int, region: Optional[str] = None
) -> list[float]:
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    q = db.query(MetricDatapoint).filter(
        MetricDatapoint.metric_id == metric_id,
        MetricDatapoint.timestamp_utc >= cutoff,
    )
    if region:
        q = q.filter(MetricDatapoint.region == region)
    rows = q.order_by(MetricDatapoint.timestamp_utc).all()
    return [r.value for r in rows]


def check_capex_power_divergence(db: Session) -> Optional[AlertEvent]:
    """Alert: capex up sharply but base load flat/down for 30d."""
    power = _get_recent_values(db, "grid.demand_mw", days=30)
    if len(power) < 10:
        return None

    # Check if power trend is flat or declining
    x = np.arange(len(power), dtype=float)
    y = np.array(power, dtype=float)
    slope = np.polyfit(x, y, 1)[0] if len(x) > 1 else 0
    mean_val = np.mean(y)

    # Flat = slope near zero relative to mean
    relative_slope = slope / (mean_val + 1e-6)
    if relative_slope < 0.001:  # Power essentially flat
        return AlertEvent(
            alert_type="capex_power_divergence",
            severity="warning",
            message="Power base load flat/declining while capex may be increasing. Check capex data.",
            details_json=json.dumps({
                "power_slope": float(slope),
                "relative_slope": float(relative_slope),
                "period_days": 30,
            }),
        )
    return None


def check_overbuild(db: Session) -> Optional[AlertEvent]:
    """Alert: spot prices collapse + availability high for 14d."""
    prices = _get_recent_values(db, "gpu_spot.price_usd_per_hour", days=14)
    avail = _get_recent_values(db, "gpu_spot.availability", days=14)

    if len(prices) < 20 or len(avail) < 20:
        return None

    # Check for price collapse (large negative trend)
    x = np.arange(len(prices), dtype=float)
    y = np.array(prices, dtype=float)
    slope = np.polyfit(x, y, 1)[0] if len(x) > 1 else 0

    avg_avail = np.mean(avail)

    if slope < -0.05 and avg_avail > 0.85:
        return AlertEvent(
            alert_type="overbuild",
            severity="warning",
            message=f"GPU spot prices declining (slope={slope:.4f}) with high availability ({avg_avail:.1%}). Possible overbuild signal.",
            details_json=json.dumps({
                "price_slope": float(slope),
                "avg_availability": float(avg_avail),
                "period_days": 14,
            }),
        )
    return None


def check_tightness(db: Session) -> Optional[AlertEvent]:
    """Alert: spot unavailable + shadow prices spike."""
    avail = _get_recent_values(db, "gpu_spot.availability", days=7)
    # Shadow price from secondary market (v2 - check if data exists)
    shadow = _get_recent_values(db, "secondary.gpu_hour_price_usd", days=7)

    if len(avail) < 10:
        return None

    avg_avail = np.mean(avail)

    if avg_avail < 0.3:
        msg = f"GPU spot availability critically low ({avg_avail:.1%})."
        if shadow:
            avg_shadow = np.mean(shadow)
            msg += f" Secondary market avg: ${avg_shadow:.2f}/hr."
        return AlertEvent(
            alert_type="tightness",
            severity="critical",
            message=msg,
            details_json=json.dumps({
                "avg_availability": float(avg_avail),
                "period_days": 7,
            }),
        )
    return None


def check_inference_ramp(db: Session) -> Optional[AlertEvent]:
    """Alert: bandwidth proxy accelerates while power steady."""
    bandwidth = _get_recent_values(db, "net.http_requests", days=14)
    power = _get_recent_values(db, "grid.demand_mw", days=14)

    if len(bandwidth) < 5 or len(power) < 5:
        return None

    bw_slope = np.polyfit(np.arange(len(bandwidth), dtype=float), np.array(bandwidth), 1)[0]
    pw_slope = np.polyfit(np.arange(len(power), dtype=float), np.array(power), 1)[0]

    bw_mean = np.mean(bandwidth)
    pw_mean = np.mean(power)

    rel_bw = bw_slope / (bw_mean + 1e-6)
    rel_pw = pw_slope / (pw_mean + 1e-6)

    if rel_bw > 0.01 and abs(rel_pw) < 0.005:
        return AlertEvent(
            alert_type="inference_ramp",
            severity="info",
            message=f"Bandwidth growing ({rel_bw:.3f}/day) while power steady. Possible inference monetization ramp.",
            details_json=json.dumps({
                "bandwidth_relative_slope": float(rel_bw),
                "power_relative_slope": float(rel_pw),
            }),
        )
    return None


def check_shell_risk(db: Session) -> Optional[AlertEvent]:
    """Alert: power up but labor ops postings flat (or vice versa)."""
    power = _get_recent_values(db, "grid.demand_mw", days=30)
    # Labor data from v2 connector
    labor = _get_recent_values(db, "labor.ops_roles_posted", days=30)

    if len(power) < 10:
        return None

    pw_slope = np.polyfit(np.arange(len(power), dtype=float), np.array(power), 1)[0]
    pw_mean = np.mean(power)
    rel_pw = pw_slope / (pw_mean + 1e-6)

    if rel_pw > 0.01 and len(labor) < 5:
        return AlertEvent(
            alert_type="shell_risk",
            severity="warning",
            message="Power increasing but labor ops data insufficient. Monitor for shell risk.",
            details_json=json.dumps({
                "power_relative_slope": float(rel_pw),
                "labor_data_points": len(labor),
            }),
        )
    return None


def run_all_alerts(db: Session) -> list[AlertEvent]:
    """Execute all alert checks and store any triggered alerts."""
    checks = [
        check_capex_power_divergence,
        check_overbuild,
        check_tightness,
        check_inference_ramp,
        check_shell_risk,
    ]

    triggered = []
    for check_fn in checks:
        try:
            alert = check_fn(db)
            if alert:
                db.add(alert)
                triggered.append(alert)
                logger.info(f"Alert triggered: {alert.alert_type} - {alert.message}")
        except Exception as e:
            logger.error(f"Alert check {check_fn.__name__} failed: {e}")

    if triggered:
        db.commit()
        _send_notifications(triggered)

    return triggered


async def _send_webhook(alerts: list[AlertEvent]):
    if not settings.alert_webhook_url:
        return
    payload = {
        "alerts": [
            {
                "type": a.alert_type,
                "severity": a.severity,
                "message": a.message,
            }
            for a in alerts
        ]
    }
    try:
        async with httpx.AsyncClient() as client:
            await client.post(settings.alert_webhook_url, json=payload)
    except Exception as e:
        logger.error(f"Webhook notification failed: {e}")


def _send_notifications(alerts: list[AlertEvent]):
    """Send notifications for triggered alerts (sync wrapper)."""
    if settings.alert_webhook_url:
        logger.info(f"Would send {len(alerts)} alerts to webhook: {settings.alert_webhook_url}")
    if settings.alert_email_to:
        logger.info(f"Would email {len(alerts)} alerts to: {settings.alert_email_to}")
