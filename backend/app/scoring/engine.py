"""Composite Utilization Confidence Score engine.

Computes a 0-100 score from normalized component metrics,
each weighted and confidence-adjusted.
"""
import json
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional

import numpy as np
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.metrics import MetricDatapoint, DerivedMetric, ScoreSnapshot

logger = logging.getLogger(__name__)

DEFAULT_WEIGHTS = {
    "power_baseload": 25,
    "gpu_spot_tightness": 15,
    "token_deflation": 15,
    "bandwidth_proxy": 10,
    "water_anomaly": 10,
    "labor_ops_ramp": 10,
    "shadow_price_spread": 10,
    "pue_cooling": 5,
}


def _zscore_clip(values: list[float], clip: float = 3.0) -> list[float]:
    """Convert values to z-scores clipped to [-clip, clip], then normalize to [0, 1]."""
    if not values or len(values) < 2:
        return [0.5] * len(values) if values else []
    arr = np.array(values, dtype=float)
    mean = np.mean(arr)
    std = np.std(arr)
    if std < 1e-10:
        return [0.5] * len(values)
    z = np.clip((arr - mean) / std, -clip, clip)
    # Map from [-clip, clip] to [0, 1]
    normalized = (z + clip) / (2 * clip)
    return normalized.tolist()


def compute_power_baseload_score(db: Session, lookback_days: int = 30) -> dict:
    """Score based on night base load trend (higher = more utilization)."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=lookback_days)

    rows = db.query(MetricDatapoint).filter(
        MetricDatapoint.metric_id == "grid.demand_mw",
        MetricDatapoint.timestamp_utc >= cutoff,
    ).order_by(MetricDatapoint.timestamp_utc).all()

    if not rows:
        return {"score": 0.5, "confidence": 0.1, "detail": "no_data"}

    # Extract night base load (2-5 AM UTC as rough proxy)
    night_loads = []
    for r in rows:
        if r.timestamp_utc and 2 <= r.timestamp_utc.hour <= 5:
            night_loads.append(r.value)

    if len(night_loads) < 5:
        return {"score": 0.5, "confidence": 0.2, "detail": "insufficient_night_data"}

    # Compute trend: positive slope = increasing base load = more utilization
    x = np.arange(len(night_loads), dtype=float)
    y = np.array(night_loads, dtype=float)
    slope = np.polyfit(x, y, 1)[0] if len(x) > 1 else 0

    # Normalize: positive slope is good (utilization up)
    # Use a sigmoid-like mapping
    score = 1.0 / (1.0 + np.exp(-slope / (np.mean(y) * 0.01 + 1e-6)))

    avg_conf = np.mean([r.confidence for r in rows])

    return {"score": float(score), "confidence": float(avg_conf), "detail": f"slope={slope:.4f}"}


def compute_gpu_spot_tightness_score(db: Session, lookback_days: int = 14) -> dict:
    """Score based on GPU spot pricing tightness (higher price + lower availability = tighter)."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=lookback_days)

    price_rows = db.query(MetricDatapoint).filter(
        MetricDatapoint.metric_id == "gpu_spot.price_usd_per_hour",
        MetricDatapoint.timestamp_utc >= cutoff,
    ).all()

    avail_rows = db.query(MetricDatapoint).filter(
        MetricDatapoint.metric_id == "gpu_spot.availability",
        MetricDatapoint.timestamp_utc >= cutoff,
    ).all()

    if not price_rows:
        return {"score": 0.5, "confidence": 0.1, "detail": "no_data"}

    prices = [r.value for r in price_rows]
    price_zscore = _zscore_clip(prices)
    avg_price_z = float(np.mean(price_zscore)) if price_zscore else 0.5

    if avail_rows:
        availability = np.mean([r.value for r in avail_rows])
        # Lower availability = tighter
        avail_component = 1.0 - float(availability)
    else:
        avail_component = 0.5

    score = 0.6 * avg_price_z + 0.4 * avail_component
    avg_conf = np.mean([r.confidence for r in price_rows])

    return {"score": float(score), "confidence": float(avg_conf), "detail": f"price_z={avg_price_z:.3f},avail={avail_component:.3f}"}


def compute_token_deflation_score(db: Session) -> dict:
    """Score based on token price deflation (faster deflation = more efficient)."""
    rows = db.query(MetricDatapoint).filter(
        MetricDatapoint.metric_id.in_([
            "model_price.input_usd_per_1m_tokens",
            "model_price.output_usd_per_1m_tokens",
        ]),
    ).order_by(MetricDatapoint.timestamp_utc.desc()).limit(200).all()

    if not rows:
        return {"score": 0.5, "confidence": 0.1, "detail": "no_data"}

    # Group by provider, compute average
    provider_prices = {}
    for r in rows:
        if r.provider not in provider_prices:
            provider_prices[r.provider] = []
        provider_prices[r.provider].append(r.value)

    avg_prices = [np.mean(v) for v in provider_prices.values()]
    if not avg_prices:
        return {"score": 0.5, "confidence": 0.2, "detail": "no_provider_data"}

    # Lower average price = higher score (more efficient)
    median_price = float(np.median(avg_prices))
    # Normalize: prices under $1/1M = high score, over $10 = low score
    score = max(0.0, min(1.0, 1.0 - (median_price - 0.1) / 15.0))

    return {"score": score, "confidence": 0.85, "detail": f"median_price={median_price:.3f}"}


def compute_bandwidth_proxy_score(db: Session, lookback_days: int = 7) -> dict:
    """Score based on HTTP traffic trends (growth = inference ramp)."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=lookback_days)

    rows = db.query(MetricDatapoint).filter(
        MetricDatapoint.metric_id == "net.http_requests",
        MetricDatapoint.timestamp_utc >= cutoff,
    ).order_by(MetricDatapoint.timestamp_utc).all()

    if not rows:
        return {"score": 0.5, "confidence": 0.1, "detail": "no_data"}

    values = [r.value for r in rows]
    if len(values) < 3:
        return {"score": 0.5, "confidence": 0.2, "detail": "insufficient_data"}

    x = np.arange(len(values), dtype=float)
    y = np.array(values, dtype=float)
    slope = np.polyfit(x, y, 1)[0] if len(x) > 1 else 0

    score = 1.0 / (1.0 + np.exp(-slope * 10))
    avg_conf = np.mean([r.confidence for r in rows])

    return {"score": float(score), "confidence": float(avg_conf), "detail": f"slope={slope:.4f}"}


def compute_stub_score(name: str) -> dict:
    """Stub for metrics not yet implemented (v2)."""
    return {"score": 0.5, "confidence": 0.1, "detail": f"{name}_not_implemented"}


def compute_composite_score(
    db: Session,
    weights: Optional[dict[str, int]] = None,
) -> dict:
    """Compute the overall Utilization Confidence Score (0-100)."""
    w = weights or DEFAULT_WEIGHTS
    total_weight = sum(w.values())

    components = {
        "power_baseload": compute_power_baseload_score(db),
        "gpu_spot_tightness": compute_gpu_spot_tightness_score(db),
        "token_deflation": compute_token_deflation_score(db),
        "bandwidth_proxy": compute_bandwidth_proxy_score(db),
        "water_anomaly": compute_stub_score("water_anomaly"),
        "labor_ops_ramp": compute_stub_score("labor_ops_ramp"),
        "shadow_price_spread": compute_stub_score("shadow_price_spread"),
        "pue_cooling": compute_stub_score("pue_cooling"),
    }

    weighted_sum = 0.0
    for key, comp in components.items():
        weight = w.get(key, 0)
        # Apply confidence adjustment
        adjusted_score = comp["score"] * comp["confidence"]
        weighted_sum += adjusted_score * weight

    final_score = (weighted_sum / total_weight) * 100 if total_weight > 0 else 50.0
    final_score = max(0.0, min(100.0, final_score))

    result = {
        "score": round(final_score, 1),
        "components": components,
        "weights": w,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    }

    # Store snapshot
    snapshot = ScoreSnapshot(
        timestamp_utc=datetime.now(timezone.utc),
        score=final_score,
        components_json=json.dumps(components),
        weights_json=json.dumps(w),
    )
    db.add(snapshot)
    db.commit()

    return result
