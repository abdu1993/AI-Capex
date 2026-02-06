# AI Capex Efficiency Dashboard

A dashboard that tracks whether hyperscaler AI capex is translating into real, utilized compute versus idle shells. The system ingests near-real-time "exhaust" signals across power, water/cooling, bandwidth, compute pricing, and market clearing to produce:

1. Raw time series for each signal
2. Derived indicators (base load trends, spot tightness, token deflation, etc.)
3. A composite **Utilization Confidence Score** (0–100)
4. Alerts when signals diverge (e.g., capex up but power flat)

## Quick Start (GitHub Pages / Static Mode)

The dashboard runs on GitHub Pages by default with demo data. No backend required.

```bash
# Generate demo data
python3 scripts/generate_demo_data.py

# Install frontend dependencies
cd frontend && npm install

# Run locally
npx next dev
# Open http://localhost:3000
```

To deploy to GitHub Pages: push to `main` and the GitHub Actions workflow will build and deploy automatically. Go to your repo Settings > Pages and enable GitHub Pages from the Actions source.

## Full Stack (Docker Compose)

For live data ingestion with the full backend:

```bash
# Copy and configure environment
cp backend/.env.example backend/.env
# Edit backend/.env with your API keys

# Start all services
docker compose up -d

# The dashboard is at http://localhost:3000
# The API is at http://localhost:8000/api/health
```

## Architecture

```
┌─────────────────────────────────────────────────┐
│                  Frontend (Next.js)              │
│  ┌──────────┐ ┌──────────┐ ┌──────────────────┐ │
│  │ Pulse    │ │ Power &  │ │ Compute Market   │ │
│  │ Overview │ │ Water    │ │ Tightness        │ │
│  └──────────┘ └──────────┘ └──────────────────┘ │
│  ┌──────────┐ ┌──────────┐ ┌──────────────────┐ │
│  │ Token    │ │Bandwidth │ │ Ops & Buildout   │ │
│  │Economics │ │          │ │                  │ │
│  └──────────┘ └──────────┘ └──────────────────┘ │
└─────────────────────┬───────────────────────────┘
                      │
        ┌─────────────▼──────────────┐
        │  Backend (FastAPI)         │
        │  ┌─────────┐ ┌──────────┐ │
        │  │Scoring  │ │ Alerts   │ │
        │  │Engine   │ │ Engine   │ │
        │  └─────────┘ └──────────┘ │
        │  ┌─────────────────────┐  │
        │  │   Scheduler         │  │
        │  └────────┬────────────┘  │
        └───────────┼───────────────┘
                    │
    ┌───────────────▼────────────────────┐
    │        Connectors (Pluggable)      │
    │ ┌─────┐ ┌──────┐ ┌──────┐ ┌─────┐ │
    │ │ EIA │ │Cloud-│ │Token │ │ GPU │ │
    │ │Power│ │flare │ │Price │ │ Spot│ │
    │ └─────┘ └──────┘ └──────┘ └─────┘ │
    │ ┌──────┐ ┌──────┐ ┌──────────────┐ │
    │ │Water │ │Labor │ │ Secondary    │ │
    │ │(stub)│ │(stub)│ │ Market(stub) │ │
    │ └──────┘ └──────┘ └──────────────┘ │
    └────────────────────────────────────┘
                    │
        ┌───────────▼───────────┐
        │ PostgreSQL/TimescaleDB│
        └───────────────────────┘
```

## Required API Keys

| Key | Source | Purpose | Required for MVP? |
|-----|--------|---------|-------------------|
| `EIA_API_KEY` | [EIA Open Data](https://www.eia.gov/opendata/register.php) | Grid demand data (hourly) | Yes |
| `CLOUDFLARE_API_TOKEN` | [Cloudflare Dashboard](https://dash.cloudflare.com/profile/api-tokens) | Radar traffic data | Yes |
| `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` | AWS IAM | Spot instance pricing | Optional (synthetic fallback) |
| `ALERT_WEBHOOK_URL` | Any webhook endpoint | Alert notifications | Optional |

## Dashboard Panels

### Panel 1 — Pulse Overview
- Utilization Confidence Score (big number) with 7/30/90d change
- Score trend sparkline
- Component breakdown bar chart

### Panel 2 — Power & Water
- Grid demand timeseries by region (PJM, ERCOT, DUK)
- Night base load trend (2-5 AM median)

### Panel 3 — Compute Market Tightness
- GPU spot price history by type (H100, A100, A10G, L4)
- Spot availability metrics
- Multi-GPU price comparison

### Panel 4 — Token Economics
- Input/output $/1M tokens by provider and model
- Price trend over time (log scale)
- Token deflation rate table (30d/90d)

### Panel 5 — Bandwidth / Inference Exhaust
- Cloudflare Radar HTTP traffic trends by region
- Traffic growth rates (7d/30d)

### Panel 6 — Ops & Buildout
- Job postings trend (ops, construction, cooling)
- Ops/construction ratio as operationalization signal

### Panel 7 — Quarterly Fundamentals
- AI capex by provider (stacked)
- Capex-to-revenue conversion velocity
- Quarterly summary table

## Composite Score Weights

Default weights (adjustable via API or UI):

| Component | Weight | Source |
|-----------|--------|--------|
| Power/Base Load | 25 | EIA grid data |
| GPU Spot Tightness | 15 | AWS spot pricing |
| Token Deflation | 15 | API pricing snapshots |
| Bandwidth Proxy | 10 | Cloudflare Radar |
| Water Anomaly | 10 | Municipal data (v2) |
| Labor Ops Ramp | 10 | Job postings (v2) |
| Shadow Price Spread | 10 | Secondary market (v2) |
| PUE/Cooling | 5 | Sustainability reports (v2) |

Each component score is normalized to 0-1, multiplied by its confidence factor (0-1) and weight, then summed to produce the final 0-100 score.

## Alert Rules

| Alert | Trigger | Severity |
|-------|---------|----------|
| Capex-Power Divergence | Capex ↑ but base load flat/↓ for 30d | Warning |
| Overbuild | Spot prices collapse + availability high for 14d | Warning |
| Tightness | Spot unavailable + shadow prices spike | Critical |
| Inference Ramp | Bandwidth ↑ while power steady | Info |
| Shell Risk | Power ↑ but labor ops postings flat | Warning |

## Adding New Connectors

1. Create a new file in `backend/app/connectors/`
2. Extend `BaseConnector`:

```python
from app.connectors.base import BaseConnector
from app.models.metrics import MetricDatapoint

class MyConnector(BaseConnector):
    name = "my_connector"
    schema_version = "1.0"

    async def pull(self) -> list[dict]:
        # Fetch data from your source
        return [...]

    def normalize(self, raw_records) -> list[MetricDatapoint]:
        # Convert to MetricDatapoint objects
        return [MetricDatapoint(
            timestamp_utc=...,
            metric_id="my_metric.value",
            value=...,
            unit="...",
            region="...",
            source="my_source",
            provider="...",
            confidence=0.8,
        )]
```

3. Register it in `backend/app/scheduler.py`
4. Add a scoring function in `backend/app/scoring/engine.py` if it should contribute to the composite score

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/health` | GET | Health check |
| `/api/metrics/timeseries?metric_id=...&days=7` | GET | Raw time series |
| `/api/metrics/latest?metric_id=...` | GET | Latest values |
| `/api/metrics/summary` | GET | Available metrics summary |
| `/api/score` | GET | Current utilization confidence score |
| `/api/score/history?days=30` | GET | Score history |
| `/api/score/weights` | POST | Compute score with custom weights |
| `/api/alerts?days=7` | GET | Recent alerts |
| `/api/alerts/{id}/acknowledge` | POST | Acknowledge an alert |
| `/api/connectors/status` | GET | Connector health status |
| `/api/token-pricing` | GET | Token pricing by provider/model |

## Data Handling

- Every connector logs: last successful pull, row counts, rate-limit events, schema version
- Raw JSON responses are stored compressed for auditability
- Confidence scores per metric: direct physical (power, 0.95) > market-based (spot, 0.85) > text-mined (0.5)

## Implementation Status

### MVP (Complete)
- [x] EIA power demand + base-load calculations
- [x] Cloudflare Radar traffic proxy
- [x] Token pricing snapshots (daily)
- [x] GPU spot pricing connector (AWS + synthetic fallback)
- [x] Composite score + alerts
- [x] Full dashboard with 7 panels
- [x] GitHub Pages static deployment

### v2 (Stubs Ready)
- [ ] Water usage (municipal data)
- [ ] Labor postings (job board scraping)
- [ ] Secondary market compute pricing
- [ ] PUE/cooling document ingestion
- [ ] Cooling consumables index
- [ ] IX utilization
- [ ] GPU failure/RMA velocity
- [ ] Silicon sovereignty index
