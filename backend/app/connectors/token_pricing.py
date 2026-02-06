"""Token pricing connector.

Tracks AI model API pricing across providers to measure
token deflation and relative efficiency.
"""
import hashlib
import json
import logging
from datetime import datetime, timezone
from typing import Any

from app.connectors.base import BaseConnector
from app.models.metrics import MetricDatapoint

logger = logging.getLogger(__name__)

# Known pricing data - updated via manual config or automated scraping
# Prices in USD per 1M tokens
PRICING_CATALOG = [
    # OpenAI
    {"provider": "OpenAI", "model": "gpt-4o", "input": 2.50, "output": 10.00, "family": "GPT-4o"},
    {"provider": "OpenAI", "model": "gpt-4o-mini", "input": 0.15, "output": 0.60, "family": "GPT-4o-mini"},
    {"provider": "OpenAI", "model": "o1", "input": 15.00, "output": 60.00, "family": "o1"},
    {"provider": "OpenAI", "model": "o3-mini", "input": 1.10, "output": 4.40, "family": "o3"},
    # Anthropic
    {"provider": "Anthropic", "model": "claude-sonnet-4", "input": 3.00, "output": 15.00, "family": "Claude-Sonnet"},
    {"provider": "Anthropic", "model": "claude-haiku-3.5", "input": 0.80, "output": 4.00, "family": "Claude-Haiku"},
    # Google
    {"provider": "Google", "model": "gemini-2.0-flash", "input": 0.10, "output": 0.40, "family": "Gemini-Flash"},
    {"provider": "Google", "model": "gemini-1.5-pro", "input": 1.25, "output": 5.00, "family": "Gemini-Pro"},
    # Amazon
    {"provider": "Amazon", "model": "nova-pro", "input": 0.80, "output": 3.20, "family": "Nova-Pro"},
    {"provider": "Amazon", "model": "nova-lite", "input": 0.06, "output": 0.24, "family": "Nova-Lite"},
]


class TokenPricingConnector(BaseConnector):
    name = "token_pricing"
    schema_version = "1.0"

    async def pull(self) -> list[dict[str, Any]]:
        """Return current pricing catalog as records.

        In production, this would scrape pricing pages and detect changes.
        For MVP, we use a static catalog that can be updated.
        """
        now = datetime.now(timezone.utc).isoformat()
        catalog_hash = hashlib.sha256(
            json.dumps(PRICING_CATALOG).encode()
        ).hexdigest()[:16]

        return [{
            "catalog": PRICING_CATALOG,
            "snapshot_time": now,
            "catalog_hash": catalog_hash,
        }]

    def normalize(self, raw_records: list[dict[str, Any]]) -> list[MetricDatapoint]:
        datapoints = []
        for record in raw_records:
            ts = datetime.fromisoformat(record["snapshot_time"])
            for entry in record.get("catalog", []):
                # Input price
                datapoints.append(MetricDatapoint(
                    timestamp_utc=ts,
                    metric_id="model_price.input_usd_per_1m_tokens",
                    value=entry["input"],
                    unit="USD/1M_tokens",
                    region="global",
                    source="pricing_catalog",
                    provider=entry["provider"],
                    confidence=0.9,
                    metadata_json=json.dumps({
                        "model": entry["model"],
                        "family": entry["family"],
                    }),
                ))
                # Output price
                datapoints.append(MetricDatapoint(
                    timestamp_utc=ts,
                    metric_id="model_price.output_usd_per_1m_tokens",
                    value=entry["output"],
                    unit="USD/1M_tokens",
                    region="global",
                    source="pricing_catalog",
                    provider=entry["provider"],
                    confidence=0.9,
                    metadata_json=json.dumps({
                        "model": entry["model"],
                        "family": entry["family"],
                    }),
                ))
        return datapoints
