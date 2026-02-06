from sqlalchemy import (
    Column, Integer, Float, String, DateTime, Text, Index
)
from sqlalchemy.sql import func
from app.database import Base


class MetricDatapoint(Base):
    """Core time-series table for all metric datapoints."""
    __tablename__ = "metric_datapoints"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp_utc = Column(DateTime(timezone=True), nullable=False, index=True)
    metric_id = Column(String(128), nullable=False, index=True)
    value = Column(Float, nullable=False)
    unit = Column(String(64), nullable=False)
    region = Column(String(128), nullable=True)
    source = Column(String(128), nullable=False)
    provider = Column(String(128), nullable=True)
    confidence = Column(Float, nullable=False, default=0.5)
    metadata_json = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index("ix_metric_ts", "metric_id", "timestamp_utc"),
        Index("ix_metric_region", "metric_id", "region"),
        Index("ix_metric_provider", "metric_id", "provider"),
    )


class DerivedMetric(Base):
    """Derived / computed metrics stored for fast querying."""
    __tablename__ = "derived_metrics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp_utc = Column(DateTime(timezone=True), nullable=False, index=True)
    metric_id = Column(String(128), nullable=False, index=True)
    value = Column(Float, nullable=False)
    unit = Column(String(64), nullable=False)
    region = Column(String(128), nullable=True)
    provider = Column(String(128), nullable=True)
    confidence = Column(Float, nullable=False, default=0.5)
    components_json = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index("ix_derived_ts", "metric_id", "timestamp_utc"),
    )


class ConnectorStatus(Base):
    """Track connector health and last pull."""
    __tablename__ = "connector_status"

    id = Column(Integer, primary_key=True, autoincrement=True)
    connector_name = Column(String(128), unique=True, nullable=False)
    last_success_utc = Column(DateTime(timezone=True), nullable=True)
    last_failure_utc = Column(DateTime(timezone=True), nullable=True)
    last_row_count = Column(Integer, nullable=True)
    rate_limit_events = Column(Integer, default=0)
    schema_version = Column(String(32), nullable=True)
    status = Column(String(32), default="unknown")
    error_message = Column(Text, nullable=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class RawResponse(Base):
    """Store raw JSON responses for auditability."""
    __tablename__ = "raw_responses"

    id = Column(Integer, primary_key=True, autoincrement=True)
    connector_name = Column(String(128), nullable=False, index=True)
    timestamp_utc = Column(DateTime(timezone=True), nullable=False)
    response_hash = Column(String(64), nullable=True)
    response_compressed = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class AlertEvent(Base):
    """Record triggered alerts."""
    __tablename__ = "alert_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    alert_type = Column(String(128), nullable=False, index=True)
    severity = Column(String(32), nullable=False, default="warning")
    message = Column(Text, nullable=False)
    details_json = Column(Text, nullable=True)
    acknowledged = Column(Integer, default=0)
    triggered_at = Column(DateTime(timezone=True), server_default=func.now())


class ScoreSnapshot(Base):
    """Utilization Confidence Score snapshots."""
    __tablename__ = "score_snapshots"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp_utc = Column(DateTime(timezone=True), nullable=False, index=True)
    score = Column(Float, nullable=False)
    components_json = Column(Text, nullable=False)
    weights_json = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
