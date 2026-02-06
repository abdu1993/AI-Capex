"""API routes for the AI Capex Dashboard."""
import json
from datetime import datetime, timezone, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy import func, desc
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.metrics import (
    MetricDatapoint, DerivedMetric, ConnectorStatus,
    AlertEvent, ScoreSnapshot,
)
from app.scoring.engine import compute_composite_score, DEFAULT_WEIGHTS

router = APIRouter()


@router.get("/health")
def health_check():
    return {"status": "ok", "timestamp": datetime.now(timezone.utc).isoformat()}


@router.get("/metrics/timeseries")
def get_timeseries(
    metric_id: str,
    region: Optional[str] = None,
    provider: Optional[str] = None,
    days: int = Query(default=7, ge=1, le=365),
    db: Session = Depends(get_db),
):
    """Get raw time series data for a specific metric."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    q = db.query(MetricDatapoint).filter(
        MetricDatapoint.metric_id == metric_id,
        MetricDatapoint.timestamp_utc >= cutoff,
    )
    if region:
        q = q.filter(MetricDatapoint.region == region)
    if provider:
        q = q.filter(MetricDatapoint.provider == provider)

    rows = q.order_by(MetricDatapoint.timestamp_utc).limit(5000).all()

    return {
        "metric_id": metric_id,
        "count": len(rows),
        "data": [
            {
                "timestamp": r.timestamp_utc.isoformat() if r.timestamp_utc else None,
                "value": r.value,
                "unit": r.unit,
                "region": r.region,
                "provider": r.provider,
                "confidence": r.confidence,
                "metadata": json.loads(r.metadata_json) if r.metadata_json else None,
            }
            for r in rows
        ],
    }


@router.get("/metrics/latest")
def get_latest_metrics(
    metric_id: str,
    db: Session = Depends(get_db),
):
    """Get the latest value for each region/provider combination."""
    subq = (
        db.query(
            MetricDatapoint.region,
            MetricDatapoint.provider,
            func.max(MetricDatapoint.timestamp_utc).label("max_ts"),
        )
        .filter(MetricDatapoint.metric_id == metric_id)
        .group_by(MetricDatapoint.region, MetricDatapoint.provider)
        .subquery()
    )

    rows = (
        db.query(MetricDatapoint)
        .join(
            subq,
            (MetricDatapoint.region == subq.c.region)
            & (MetricDatapoint.provider == subq.c.provider)
            & (MetricDatapoint.timestamp_utc == subq.c.max_ts)
            & (MetricDatapoint.metric_id == metric_id),
        )
        .all()
    )

    return {
        "metric_id": metric_id,
        "data": [
            {
                "timestamp": r.timestamp_utc.isoformat() if r.timestamp_utc else None,
                "value": r.value,
                "unit": r.unit,
                "region": r.region,
                "provider": r.provider,
                "confidence": r.confidence,
                "metadata": json.loads(r.metadata_json) if r.metadata_json else None,
            }
            for r in rows
        ],
    }


@router.get("/metrics/summary")
def get_metrics_summary(db: Session = Depends(get_db)):
    """Get summary of all available metrics."""
    results = (
        db.query(
            MetricDatapoint.metric_id,
            func.count(MetricDatapoint.id).label("count"),
            func.min(MetricDatapoint.timestamp_utc).label("min_ts"),
            func.max(MetricDatapoint.timestamp_utc).label("max_ts"),
        )
        .group_by(MetricDatapoint.metric_id)
        .all()
    )

    return {
        "metrics": [
            {
                "metric_id": r.metric_id,
                "count": r.count,
                "earliest": r.min_ts.isoformat() if r.min_ts else None,
                "latest": r.max_ts.isoformat() if r.max_ts else None,
            }
            for r in results
        ]
    }


@router.get("/score")
def get_utilization_score(
    db: Session = Depends(get_db),
):
    """Compute and return the current Utilization Confidence Score."""
    return compute_composite_score(db)


@router.get("/score/history")
def get_score_history(
    days: int = Query(default=30, ge=1, le=365),
    db: Session = Depends(get_db),
):
    """Get historical score snapshots."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    rows = (
        db.query(ScoreSnapshot)
        .filter(ScoreSnapshot.timestamp_utc >= cutoff)
        .order_by(ScoreSnapshot.timestamp_utc)
        .limit(1000)
        .all()
    )
    return {
        "data": [
            {
                "timestamp": r.timestamp_utc.isoformat() if r.timestamp_utc else None,
                "score": r.score,
                "components": json.loads(r.components_json) if r.components_json else None,
            }
            for r in rows
        ]
    }


@router.post("/score/weights")
def update_score_weights(
    weights: dict[str, int],
    db: Session = Depends(get_db),
):
    """Compute score with custom weights."""
    return compute_composite_score(db, weights=weights)


@router.get("/alerts")
def get_alerts(
    days: int = Query(default=7, ge=1, le=90),
    severity: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """Get recent alerts."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    q = db.query(AlertEvent).filter(AlertEvent.triggered_at >= cutoff)
    if severity:
        q = q.filter(AlertEvent.severity == severity)
    rows = q.order_by(desc(AlertEvent.triggered_at)).limit(100).all()
    return {
        "alerts": [
            {
                "id": a.id,
                "type": a.alert_type,
                "severity": a.severity,
                "message": a.message,
                "details": json.loads(a.details_json) if a.details_json else None,
                "acknowledged": bool(a.acknowledged),
                "triggered_at": a.triggered_at.isoformat() if a.triggered_at else None,
            }
            for a in rows
        ]
    }


@router.post("/alerts/{alert_id}/acknowledge")
def acknowledge_alert(alert_id: int, db: Session = Depends(get_db)):
    """Acknowledge an alert."""
    alert = db.query(AlertEvent).filter(AlertEvent.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.acknowledged = 1
    db.commit()
    return {"status": "acknowledged"}


@router.get("/connectors/status")
def get_connector_status(db: Session = Depends(get_db)):
    """Get status of all connectors."""
    rows = db.query(ConnectorStatus).all()
    return {
        "connectors": [
            {
                "name": c.connector_name,
                "status": c.status,
                "last_success": c.last_success_utc.isoformat() if c.last_success_utc else None,
                "last_failure": c.last_failure_utc.isoformat() if c.last_failure_utc else None,
                "last_row_count": c.last_row_count,
                "rate_limit_events": c.rate_limit_events,
                "schema_version": c.schema_version,
                "error": c.error_message,
            }
            for c in rows
        ]
    }


@router.get("/token-pricing")
def get_token_pricing(
    provider: Optional[str] = None,
    days: int = Query(default=90, ge=1, le=365),
    db: Session = Depends(get_db),
):
    """Get token pricing data grouped by provider and model."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    q = db.query(MetricDatapoint).filter(
        MetricDatapoint.metric_id.in_([
            "model_price.input_usd_per_1m_tokens",
            "model_price.output_usd_per_1m_tokens",
        ]),
        MetricDatapoint.timestamp_utc >= cutoff,
    )
    if provider:
        q = q.filter(MetricDatapoint.provider == provider)

    rows = q.order_by(MetricDatapoint.timestamp_utc).all()

    # Group by provider/model
    grouped = {}
    for r in rows:
        meta = json.loads(r.metadata_json) if r.metadata_json else {}
        key = f"{r.provider}/{meta.get('model', 'unknown')}"
        if key not in grouped:
            grouped[key] = {"provider": r.provider, "model": meta.get("model"), "family": meta.get("family"), "prices": []}
        price_type = "input" if "input" in r.metric_id else "output"
        grouped[key]["prices"].append({
            "timestamp": r.timestamp_utc.isoformat() if r.timestamp_utc else None,
            "type": price_type,
            "value": r.value,
            "unit": r.unit,
        })

    return {"data": list(grouped.values())}
