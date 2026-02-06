"""EIA Hourly Electric Grid Monitor connector.

Pulls near-real-time grid demand data from the EIA API v2
for regions relevant to data center clusters.
"""
import logging
from datetime import datetime, timezone, timedelta
from typing import Any

from app.config import settings
from app.connectors.base import BaseConnector
from app.models.metrics import MetricDatapoint

logger = logging.getLogger(__name__)

# Data center-relevant balancing authorities
REGIONS = {
    "PJM": {"ba": "PJM", "label": "PJM (Data Center Alley)"},
    "ERCO": {"ba": "ERCO", "label": "ERCOT (Texas)"},
    "DUK": {"ba": "DUK", "label": "Duke Energy Carolinas"},
    "SC": {"ba": "SC", "label": "South Carolina"},
}

EIA_API_BASE = "https://api.eia.gov/v2/electricity/rto/region-data/data/"


class EIAPowerConnector(BaseConnector):
    name = "eia_power"
    schema_version = "1.0"

    async def pull(self) -> list[dict[str, Any]]:
        if not settings.eia_api_key:
            logger.warning("EIA API key not configured, returning empty data")
            return []

        end = datetime.now(timezone.utc)
        start = end - timedelta(hours=48)

        all_records = []
        for region_key, region_info in REGIONS.items():
            params = {
                "api_key": settings.eia_api_key,
                "frequency": "hourly",
                "data[0]": "value",
                "facets[respondent][]": region_info["ba"],
                "facets[type][]": "D",  # Demand
                "start": start.strftime("%Y-%m-%dT%H"),
                "end": end.strftime("%Y-%m-%dT%H"),
                "sort[0][column]": "period",
                "sort[0][direction]": "desc",
                "length": "500",
            }
            resp = await self.client.get(EIA_API_BASE, params=params)
            resp.raise_for_status()
            data = resp.json()
            records = data.get("response", {}).get("data", [])
            for r in records:
                r["_region_key"] = region_key
                r["_region_label"] = region_info["label"]
            all_records.extend(records)

        return all_records

    def normalize(self, raw_records: list[dict[str, Any]]) -> list[MetricDatapoint]:
        datapoints = []
        for r in raw_records:
            try:
                period_str = r.get("period", "")
                ts = datetime.strptime(period_str, "%Y-%m-%dT%H").replace(
                    tzinfo=timezone.utc
                )
                value = float(r.get("value", 0))
                datapoints.append(MetricDatapoint(
                    timestamp_utc=ts,
                    metric_id="grid.demand_mw",
                    value=value,
                    unit="MW",
                    region=r.get("_region_key", "unknown"),
                    source="eia_930",
                    provider="market-wide",
                    confidence=0.95,
                ))
            except (ValueError, TypeError) as e:
                logger.warning(f"Skipping EIA record: {e}")
        return datapoints
