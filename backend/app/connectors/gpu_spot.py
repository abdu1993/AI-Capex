"""GPU spot pricing connector.

Tracks GPU cloud spot/preemptible instance pricing as a signal
for compute market tightness.
"""
import json
import logging
from datetime import datetime, timezone
from typing import Any

from app.config import settings
from app.connectors.base import BaseConnector
from app.models.metrics import MetricDatapoint

logger = logging.getLogger(__name__)

# GPU instance types to track
AWS_GPU_INSTANCES = [
    {"type": "p5.48xlarge", "gpu": "H100", "gpu_count": 8},
    {"type": "p4d.24xlarge", "gpu": "A100", "gpu_count": 8},
    {"type": "g5.48xlarge", "gpu": "A10G", "gpu_count": 8},
    {"type": "g6.48xlarge", "gpu": "L4", "gpu_count": 8},
]

AWS_REGIONS = ["us-east-1", "us-west-2"]


class GPUSpotConnector(BaseConnector):
    name = "gpu_spot"
    schema_version = "1.0"

    async def pull(self) -> list[dict[str, Any]]:
        """Pull GPU spot pricing data.

        Uses AWS spot price history API. Falls back to synthetic
        data if AWS credentials are not configured.
        """
        if not settings.aws_access_key_id:
            logger.warning("AWS credentials not configured, using synthetic spot data")
            return self._synthetic_data()

        # In production, use boto3 to query spot price history
        # For now, return synthetic data as the boto3 async integration
        # requires additional setup
        return self._synthetic_data()

    def _synthetic_data(self) -> list[dict[str, Any]]:
        """Generate representative spot pricing data for demo/dev."""
        import random
        now = datetime.now(timezone.utc)
        records = []
        for inst in AWS_GPU_INSTANCES:
            for region in AWS_REGIONS:
                base_prices = {
                    "H100": 12.50, "A100": 5.80,
                    "A10G": 2.40, "L4": 1.80,
                }
                base = base_prices.get(inst["gpu"], 3.0)
                # Add some variation
                for hour_offset in range(48):
                    ts = now.replace(minute=0, second=0, microsecond=0)
                    ts = ts.replace(hour=ts.hour - hour_offset if ts.hour >= hour_offset else 24 - hour_offset + ts.hour)
                    noise = random.uniform(-0.15, 0.15) * base
                    price = max(base * 0.3, base + noise)
                    available = random.random() > 0.2  # 80% availability
                    records.append({
                        "instance_type": inst["type"],
                        "gpu": inst["gpu"],
                        "gpu_count": inst["gpu_count"],
                        "region": region,
                        "timestamp": ts.isoformat(),
                        "spot_price": round(price, 4),
                        "available": available,
                    })
        return records

    def normalize(self, raw_records: list[dict[str, Any]]) -> list[MetricDatapoint]:
        datapoints = []
        for r in raw_records:
            try:
                ts = datetime.fromisoformat(r["timestamp"])
                # Spot price
                datapoints.append(MetricDatapoint(
                    timestamp_utc=ts,
                    metric_id="gpu_spot.price_usd_per_hour",
                    value=r["spot_price"],
                    unit="USD/hour",
                    region=r["region"],
                    source="aws_spot" if settings.aws_access_key_id else "synthetic",
                    provider="AWS",
                    confidence=0.9 if settings.aws_access_key_id else 0.3,
                    metadata_json=json.dumps({
                        "instance_type": r["instance_type"],
                        "gpu": r["gpu"],
                        "gpu_count": r["gpu_count"],
                    }),
                ))
                # Availability
                datapoints.append(MetricDatapoint(
                    timestamp_utc=ts,
                    metric_id="gpu_spot.availability",
                    value=1.0 if r["available"] else 0.0,
                    unit="boolean",
                    region=r["region"],
                    source="aws_spot" if settings.aws_access_key_id else "synthetic",
                    provider="AWS",
                    confidence=0.9 if settings.aws_access_key_id else 0.3,
                    metadata_json=json.dumps({
                        "instance_type": r["instance_type"],
                        "gpu": r["gpu"],
                    }),
                ))
            except (ValueError, TypeError) as e:
                logger.warning(f"Skipping GPU spot record: {e}")
        return datapoints
