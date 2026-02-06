"""Stub connectors for v2 metrics.

These provide the interface and can be filled in when data sources
become available. They also support manual CSV upload.
"""
import json
import logging
from datetime import datetime, timezone
from typing import Any

from app.connectors.base import BaseConnector
from app.models.metrics import MetricDatapoint

logger = logging.getLogger(__name__)


class WaterUsageConnector(BaseConnector):
    """D) PUE + Cooling / E) Cooling Water Draw connector stub."""
    name = "water_usage"
    schema_version = "1.0"

    async def pull(self) -> list[dict[str, Any]]:
        logger.info("Water usage connector is a stub - use manual CSV upload")
        return []

    def normalize(self, raw_records: list[dict[str, Any]]) -> list[MetricDatapoint]:
        datapoints = []
        for r in raw_records:
            ts = datetime.fromisoformat(r.get("timestamp", datetime.now(timezone.utc).isoformat()))
            datapoints.append(MetricDatapoint(
                timestamp_utc=ts,
                metric_id="water.usage_gallons",
                value=float(r.get("value", 0)),
                unit="gallons",
                region=r.get("region", "unknown"),
                source=r.get("source", "manual"),
                provider=r.get("provider", "market-wide"),
                confidence=float(r.get("confidence", 0.6)),
            ))
        return datapoints


class CoolingConsumablesConnector(BaseConnector):
    """F) Cooling Chemicals connector stub."""
    name = "cooling_consumables"
    schema_version = "1.0"

    async def pull(self) -> list[dict[str, Any]]:
        logger.info("Cooling consumables connector is a stub - use manual data entry")
        return []

    def normalize(self, raw_records: list[dict[str, Any]]) -> list[MetricDatapoint]:
        return []


class IXUtilizationConnector(BaseConnector):
    """H) Internet Exchange connector stub."""
    name = "ix_utilization"
    schema_version = "1.0"

    async def pull(self) -> list[dict[str, Any]]:
        logger.info("IX utilization connector is a stub")
        return []

    def normalize(self, raw_records: list[dict[str, Any]]) -> list[MetricDatapoint]:
        return []


class GPUFailureConnector(BaseConnector):
    """I) GPU Failure / RMA Velocity connector stub."""
    name = "gpu_failure"
    schema_version = "1.0"

    async def pull(self) -> list[dict[str, Any]]:
        logger.info("GPU failure connector is a stub")
        return []

    def normalize(self, raw_records: list[dict[str, Any]]) -> list[MetricDatapoint]:
        return []


class LaborUtilizationConnector(BaseConnector):
    """J) Labor Utilization connector stub."""
    name = "labor_utilization"
    schema_version = "1.0"

    async def pull(self) -> list[dict[str, Any]]:
        logger.info("Labor utilization connector is a stub")
        return []

    def normalize(self, raw_records: list[dict[str, Any]]) -> list[MetricDatapoint]:
        return []


class SecondaryMarketConnector(BaseConnector):
    """K) Secondary Market Compute connector stub."""
    name = "secondary_market"
    schema_version = "1.0"

    async def pull(self) -> list[dict[str, Any]]:
        logger.info("Secondary market connector is a stub - use manual CSV upload")
        return []

    def normalize(self, raw_records: list[dict[str, Any]]) -> list[MetricDatapoint]:
        return []


class CapexRevenueConnector(BaseConnector):
    """L) Capex → Revenue Conversion connector stub."""
    name = "capex_revenue"
    schema_version = "1.0"

    async def pull(self) -> list[dict[str, Any]]:
        logger.info("Capex revenue connector is a stub - use manual quarterly entry")
        return []

    def normalize(self, raw_records: list[dict[str, Any]]) -> list[MetricDatapoint]:
        datapoints = []
        for r in raw_records:
            ts = datetime.fromisoformat(r.get("timestamp", datetime.now(timezone.utc).isoformat()))
            if "capex" in r:
                datapoints.append(MetricDatapoint(
                    timestamp_utc=ts,
                    metric_id="financial.ai_capex_usd",
                    value=float(r["capex"]),
                    unit="USD",
                    region="global",
                    source="manual",
                    provider=r.get("provider", "unknown"),
                    confidence=0.95,
                ))
            if "revenue" in r:
                datapoints.append(MetricDatapoint(
                    timestamp_utc=ts,
                    metric_id="financial.ai_related_revenue_usd",
                    value=float(r["revenue"]),
                    unit="USD",
                    region="global",
                    source="manual",
                    provider=r.get("provider", "unknown"),
                    confidence=0.8,
                ))
        return datapoints


class SiliconSovereigntyConnector(BaseConnector):
    """M) Silicon Sovereignty Index connector stub."""
    name = "silicon_sovereignty"
    schema_version = "1.0"

    async def pull(self) -> list[dict[str, Any]]:
        logger.info("Silicon sovereignty connector is a stub")
        return []

    def normalize(self, raw_records: list[dict[str, Any]]) -> list[MetricDatapoint]:
        return []
