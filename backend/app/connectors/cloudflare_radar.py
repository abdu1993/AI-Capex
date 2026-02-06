"""Cloudflare Radar connector for bandwidth/traffic signals.

Uses the Cloudflare Radar API to track HTTP traffic trends
by region as a proxy for inference-related egress.
"""
import logging
from datetime import datetime, timezone, timedelta
from typing import Any

from app.config import settings
from app.connectors.base import BaseConnector
from app.models.metrics import MetricDatapoint

logger = logging.getLogger(__name__)

RADAR_BASE = "https://api.cloudflare.com/client/v4/radar"

# Tracked locations (ISO alpha-2)
LOCATIONS = ["US", "US-VA", "US-TX", "US-CA", "US-OR"]


class CloudflareRadarConnector(BaseConnector):
    name = "cloudflare_radar"
    schema_version = "1.0"

    async def pull(self) -> list[dict[str, Any]]:
        if not settings.cloudflare_api_token:
            logger.warning("Cloudflare API token not configured, returning empty data")
            return []

        headers = {
            "Authorization": f"Bearer {settings.cloudflare_api_token}",
        }

        all_records = []
        end = datetime.now(timezone.utc)
        start = end - timedelta(days=7)

        # HTTP requests timeseries
        for loc in LOCATIONS:
            try:
                params = {
                    "dateStart": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "dateEnd": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "location": loc,
                    "aggInterval": "1d",
                }
                resp = await self.client.get(
                    f"{RADAR_BASE}/http/timeseries",
                    headers=headers,
                    params=params,
                )
                resp.raise_for_status()
                data = resp.json()
                series = data.get("result", {}).get("serie_0", {})
                timestamps = series.get("timestamps", [])
                values = series.get("values", [])
                for ts_str, val in zip(timestamps, values):
                    all_records.append({
                        "type": "http_requests",
                        "location": loc,
                        "timestamp": ts_str,
                        "value": val,
                    })
            except Exception as e:
                logger.warning(f"Cloudflare Radar error for {loc}: {e}")

        return all_records

    def normalize(self, raw_records: list[dict[str, Any]]) -> list[MetricDatapoint]:
        datapoints = []
        for r in raw_records:
            try:
                ts_str = r.get("timestamp", "")
                ts = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
                value = float(r.get("value", 0))
                metric_id = f"net.{r.get('type', 'http_requests')}"
                datapoints.append(MetricDatapoint(
                    timestamp_utc=ts,
                    metric_id=metric_id,
                    value=value,
                    unit="index",
                    region=r.get("location", "US"),
                    source="cloudflare_radar",
                    provider="market-wide",
                    confidence=0.8,
                ))
            except (ValueError, TypeError) as e:
                logger.warning(f"Skipping Cloudflare record: {e}")
        return datapoints
