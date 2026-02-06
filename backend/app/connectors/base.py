"""Base connector class for all data source connectors."""
import hashlib
import json
import logging
import zlib
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any

import httpx
from sqlalchemy.orm import Session

from app.models.metrics import ConnectorStatus, MetricDatapoint, RawResponse

logger = logging.getLogger(__name__)


class BaseConnector(ABC):
    """Base class for data source connectors.

    Each connector follows the pattern: pull -> normalize -> store.
    """

    name: str = "base"
    schema_version: str = "1.0"

    def __init__(self, db: Session):
        self.db = db
        self.client = httpx.AsyncClient(timeout=30.0)

    async def close(self):
        await self.client.aclose()

    @abstractmethod
    async def pull(self) -> list[dict[str, Any]]:
        """Pull raw data from the source. Returns list of raw records."""
        ...

    @abstractmethod
    def normalize(self, raw_records: list[dict[str, Any]]) -> list[MetricDatapoint]:
        """Normalize raw records into MetricDatapoint objects."""
        ...

    async def run(self) -> int:
        """Execute the full pull -> normalize -> store pipeline."""
        status = self._get_or_create_status()
        try:
            raw_records = await self.pull()
            self._store_raw(raw_records)
            datapoints = self.normalize(raw_records)
            self._store_datapoints(datapoints)
            status.last_success_utc = datetime.now(timezone.utc)
            status.last_row_count = len(datapoints)
            status.status = "ok"
            status.error_message = None
            status.schema_version = self.schema_version
            self.db.commit()
            logger.info(f"[{self.name}] Stored {len(datapoints)} datapoints")
            return len(datapoints)
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                status.rate_limit_events = (status.rate_limit_events or 0) + 1
                status.status = "rate_limited"
            else:
                status.status = "error"
            status.last_failure_utc = datetime.now(timezone.utc)
            status.error_message = str(e)
            self.db.commit()
            logger.error(f"[{self.name}] HTTP error: {e}")
            raise
        except Exception as e:
            status.last_failure_utc = datetime.now(timezone.utc)
            status.status = "error"
            status.error_message = str(e)
            self.db.commit()
            logger.error(f"[{self.name}] Error: {e}")
            raise

    def _get_or_create_status(self) -> ConnectorStatus:
        status = self.db.query(ConnectorStatus).filter_by(
            connector_name=self.name
        ).first()
        if not status:
            status = ConnectorStatus(connector_name=self.name, status="new")
            self.db.add(status)
            self.db.flush()
        return status

    def _store_raw(self, raw_records: list[dict[str, Any]]):
        raw_json = json.dumps(raw_records, default=str)
        compressed = zlib.compress(raw_json.encode()).hex()
        response_hash = hashlib.sha256(raw_json.encode()).hexdigest()[:16]
        self.db.add(RawResponse(
            connector_name=self.name,
            timestamp_utc=datetime.now(timezone.utc),
            response_hash=response_hash,
            response_compressed=compressed,
        ))

    def _store_datapoints(self, datapoints: list[MetricDatapoint]):
        for dp in datapoints:
            self.db.add(dp)
