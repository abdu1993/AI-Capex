#!/usr/bin/env python3
"""Generate demo/static JSON data files for GitHub Pages mode.

This script creates realistic synthetic data that the frontend
can consume without needing a live backend.
"""
import json
import math
import os
import random
from datetime import datetime, timedelta, timezone

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend", "public", "data")
random.seed(42)


def ts(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def generate_power_data():
    """Generate EIA-style grid demand data for data center regions."""
    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    regions = {
        "PJM": {"base": 85000, "amplitude": 15000, "dc_growth": 0.0003},
        "ERCO": {"base": 45000, "amplitude": 12000, "dc_growth": 0.0002},
        "DUK": {"base": 18000, "amplitude": 4000, "dc_growth": 0.0001},
    }

    data = {}
    for region, params in regions.items():
        series = []
        for h in range(720):  # 30 days of hourly
            t = now - timedelta(hours=720 - h)
            hour = t.hour
            # Diurnal pattern
            diurnal = math.sin((hour - 6) * math.pi / 12) * params["amplitude"]
            # Growth trend
            trend = params["base"] * params["dc_growth"] * h
            # Weekend dip
            weekend = -2000 if t.weekday() >= 5 else 0
            # Noise
            noise = random.gauss(0, params["base"] * 0.01)
            value = params["base"] + diurnal + trend + weekend + noise
            series.append({
                "timestamp": ts(t),
                "value": round(value, 1),
                "unit": "MW",
            })
        data[region] = series

    # Compute night base load
    night_base = {}
    for region, series in data.items():
        night_vals = []
        current_date = None
        daily_nights = []
        for pt in series:
            t = datetime.fromisoformat(pt["timestamp"].replace("Z", "+00:00"))
            if 2 <= t.hour <= 5:
                daily_nights.append(pt["value"])
            date_str = t.strftime("%Y-%m-%d")
            if date_str != current_date and daily_nights:
                import statistics
                night_vals.append({
                    "date": current_date,
                    "value": round(statistics.median(daily_nights), 1),
                })
                daily_nights = []
            current_date = date_str
        night_base[region] = night_vals

    return {"timeseries": data, "night_base_load": night_base}


def generate_gpu_spot_data():
    """Generate GPU spot pricing and availability data."""
    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    gpus = {
        "H100": {"base": 12.50, "volatility": 0.15, "trend": 0.002},
        "A100": {"base": 5.80, "volatility": 0.12, "trend": -0.001},
        "A10G": {"base": 2.40, "volatility": 0.10, "trend": -0.002},
        "L4": {"base": 1.80, "volatility": 0.08, "trend": -0.001},
    }
    regions = ["us-east-1", "us-west-2"]

    data = {}
    for gpu, params in gpus.items():
        for region in regions:
            key = f"{gpu}/{region}"
            series = []
            price = params["base"]
            for h in range(720):
                t = now - timedelta(hours=720 - h)
                # Random walk with mean reversion
                shock = random.gauss(0, params["volatility"] * params["base"])
                reversion = (params["base"] - price) * 0.02
                price = max(params["base"] * 0.3, price + shock + reversion + params["trend"])
                avail = 1 if random.random() > (0.15 + 0.1 * (price / params["base"] - 1)) else 0
                series.append({
                    "timestamp": ts(t),
                    "price": round(price, 4),
                    "available": avail,
                    "gpu": gpu,
                    "region": region,
                })
            data[key] = series

    return data


def generate_token_pricing_data():
    """Generate token pricing snapshots over time."""
    now = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)

    models = [
        {"provider": "OpenAI", "model": "gpt-4o", "input_start": 5.00, "output_start": 15.00, "deflation": 0.03, "family": "GPT-4o"},
        {"provider": "OpenAI", "model": "gpt-4o-mini", "input_start": 0.30, "output_start": 1.20, "deflation": 0.04, "family": "GPT-4o-mini"},
        {"provider": "OpenAI", "model": "o3-mini", "input_start": 1.10, "output_start": 4.40, "deflation": 0.02, "family": "o3"},
        {"provider": "Anthropic", "model": "claude-sonnet-4", "input_start": 3.00, "output_start": 15.00, "deflation": 0.025, "family": "Claude-Sonnet"},
        {"provider": "Anthropic", "model": "claude-haiku-3.5", "input_start": 1.00, "output_start": 5.00, "deflation": 0.035, "family": "Claude-Haiku"},
        {"provider": "Google", "model": "gemini-2.0-flash", "input_start": 0.15, "output_start": 0.60, "deflation": 0.05, "family": "Gemini-Flash"},
        {"provider": "Google", "model": "gemini-1.5-pro", "input_start": 2.50, "output_start": 7.50, "deflation": 0.03, "family": "Gemini-Pro"},
        {"provider": "Amazon", "model": "nova-pro", "input_start": 0.80, "output_start": 3.20, "deflation": 0.04, "family": "Nova-Pro"},
        {"provider": "Amazon", "model": "nova-lite", "input_start": 0.10, "output_start": 0.40, "deflation": 0.06, "family": "Nova-Lite"},
    ]

    data = []
    for m in models:
        snapshots = []
        for d in range(180):  # 6 months
            t = now - timedelta(days=180 - d)
            decay = (1 - m["deflation"]) ** (d / 30)
            # Step-wise price drops (quarterly)
            step = 1.0
            if d > 45:
                step = 0.85
            if d > 90:
                step = 0.70
            if d > 135:
                step = 0.60
            input_price = round(m["input_start"] * decay * step, 3)
            output_price = round(m["output_start"] * decay * step, 3)
            snapshots.append({
                "date": t.strftime("%Y-%m-%d"),
                "input_price": input_price,
                "output_price": output_price,
            })
        data.append({
            "provider": m["provider"],
            "model": m["model"],
            "family": m["family"],
            "snapshots": snapshots,
        })

    return data


def generate_bandwidth_data():
    """Generate Cloudflare Radar-style traffic data."""
    now = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    locations = {
        "US": {"base": 100, "growth": 0.002},
        "US-VA": {"base": 120, "growth": 0.004},
        "US-TX": {"base": 85, "growth": 0.003},
        "US-CA": {"base": 95, "growth": 0.0025},
        "US-OR": {"base": 70, "growth": 0.003},
    }

    data = {}
    for loc, params in locations.items():
        series = []
        for d in range(90):
            t = now - timedelta(days=90 - d)
            value = params["base"] * (1 + params["growth"] * d)
            # Weekly pattern
            value *= 1.1 if t.weekday() < 5 else 0.9
            value += random.gauss(0, params["base"] * 0.03)
            series.append({
                "date": t.strftime("%Y-%m-%d"),
                "value": round(value, 2),
                "unit": "index",
            })
        data[loc] = series

    return data


def generate_score_history():
    """Generate composite score history."""
    now = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    score = 55.0
    data = []
    for d in range(90):
        t = now - timedelta(days=90 - d)
        # Gradual improvement with noise
        score += random.gauss(0.08, 1.2)
        score = max(20, min(95, score))
        components = {
            "power_baseload": {"score": round(random.uniform(0.4, 0.8), 3), "confidence": 0.9},
            "gpu_spot_tightness": {"score": round(random.uniform(0.3, 0.7), 3), "confidence": 0.85},
            "token_deflation": {"score": round(random.uniform(0.5, 0.9), 3), "confidence": 0.8},
            "bandwidth_proxy": {"score": round(random.uniform(0.4, 0.7), 3), "confidence": 0.75},
            "water_anomaly": {"score": 0.5, "confidence": 0.1},
            "labor_ops_ramp": {"score": 0.5, "confidence": 0.1},
            "shadow_price_spread": {"score": 0.5, "confidence": 0.1},
            "pue_cooling": {"score": 0.5, "confidence": 0.1},
        }
        data.append({
            "date": t.strftime("%Y-%m-%d"),
            "score": round(score, 1),
            "components": components,
        })

    return data


def generate_alerts():
    """Generate sample alerts."""
    now = datetime.now(timezone.utc)
    return [
        {
            "id": 1,
            "type": "inference_ramp",
            "severity": "info",
            "message": "Bandwidth growing (0.004/day) while power steady in US-VA. Possible inference monetization ramp.",
            "triggered_at": ts(now - timedelta(hours=6)),
            "acknowledged": False,
        },
        {
            "id": 2,
            "type": "capex_power_divergence",
            "severity": "warning",
            "message": "Power base load flat/declining in PJM while reported capex accelerating. Monitor for shell risk.",
            "triggered_at": ts(now - timedelta(days=2)),
            "acknowledged": False,
        },
        {
            "id": 3,
            "type": "overbuild",
            "severity": "warning",
            "message": "A100 spot prices declining (slope=-0.0312) with high availability (87.2%). Possible overbuild signal.",
            "triggered_at": ts(now - timedelta(days=5)),
            "acknowledged": True,
        },
        {
            "id": 4,
            "type": "tightness",
            "severity": "critical",
            "message": "H100 spot availability critically low (22%) in us-east-1.",
            "triggered_at": ts(now - timedelta(days=1)),
            "acknowledged": False,
        },
    ]


def generate_quarterly_financials():
    """Generate quarterly capex/revenue data for major providers."""
    quarters = ["2024-Q1", "2024-Q2", "2024-Q3", "2024-Q4", "2025-Q1", "2025-Q2", "2025-Q3", "2025-Q4"]
    providers = {
        "Amazon/AWS": {"capex_base": 15.0, "rev_base": 25.0, "capex_growth": 0.12, "rev_growth": 0.08},
        "Google/Alphabet": {"capex_base": 12.0, "rev_base": 10.0, "capex_growth": 0.15, "rev_growth": 0.10},
        "Microsoft": {"capex_base": 14.0, "rev_base": 18.0, "capex_growth": 0.14, "rev_growth": 0.09},
        "Meta": {"capex_base": 9.0, "rev_base": 12.0, "capex_growth": 0.18, "rev_growth": 0.07},
    }

    data = []
    for provider, params in providers.items():
        entries = []
        for i, q in enumerate(quarters):
            capex = round(params["capex_base"] * (1 + params["capex_growth"]) ** i, 2)
            rev = round(params["rev_base"] * (1 + params["rev_growth"]) ** i, 2)
            entries.append({
                "quarter": q,
                "ai_capex_bn": capex,
                "ai_revenue_bn": rev,
                "conversion_velocity": round(rev / capex, 3) if capex > 0 else 0,
            })
        data.append({"provider": provider, "quarterly": entries})

    return data


def generate_labor_data():
    """Generate job posting data for ops/construction/cooling roles."""
    now = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    regions = ["Ashburn/Loudoun", "Dallas/DFW", "Phoenix/Mesa", "Columbus/OH"]
    data = {}
    for region in regions:
        series = []
        ops = random.randint(80, 150)
        construction = random.randint(200, 350)
        cooling = random.randint(20, 50)
        for d in range(90):
            t = now - timedelta(days=90 - d)
            ops += random.randint(-3, 5)
            construction += random.randint(-5, 3)
            cooling += random.randint(-1, 3)
            ops = max(30, ops)
            construction = max(50, construction)
            cooling = max(5, cooling)
            series.append({
                "date": t.strftime("%Y-%m-%d"),
                "ops_roles": ops,
                "construction_roles": construction,
                "cooling_roles": cooling,
            })
        data[region] = series

    return data


def generate_connector_status():
    """Generate connector health status."""
    now = datetime.now(timezone.utc)
    return [
        {"name": "eia_power", "status": "ok", "last_success": ts(now - timedelta(minutes=23)), "last_row_count": 192, "rate_limit_events": 0, "schema_version": "1.0"},
        {"name": "cloudflare_radar", "status": "ok", "last_success": ts(now - timedelta(hours=2)), "last_row_count": 35, "rate_limit_events": 1, "schema_version": "1.0"},
        {"name": "token_pricing", "status": "ok", "last_success": ts(now - timedelta(hours=8)), "last_row_count": 20, "rate_limit_events": 0, "schema_version": "1.0"},
        {"name": "gpu_spot", "status": "ok", "last_success": ts(now - timedelta(minutes=12)), "last_row_count": 384, "rate_limit_events": 0, "schema_version": "1.0"},
        {"name": "water_usage", "status": "stub", "last_success": None, "last_row_count": 0, "rate_limit_events": 0, "schema_version": "1.0"},
        {"name": "labor_utilization", "status": "stub", "last_success": None, "last_row_count": 0, "rate_limit_events": 0, "schema_version": "1.0"},
        {"name": "secondary_market", "status": "stub", "last_success": None, "last_row_count": 0, "rate_limit_events": 0, "schema_version": "1.0"},
    ]


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    datasets = {
        "power": generate_power_data(),
        "gpu_spot": generate_gpu_spot_data(),
        "token_pricing": generate_token_pricing_data(),
        "bandwidth": generate_bandwidth_data(),
        "score_history": generate_score_history(),
        "alerts": generate_alerts(),
        "quarterly_financials": generate_quarterly_financials(),
        "labor": generate_labor_data(),
        "connector_status": generate_connector_status(),
    }

    for name, data in datasets.items():
        path = os.path.join(OUTPUT_DIR, f"{name}.json")
        with open(path, "w") as f:
            json.dump(data, f, indent=2)
        print(f"Generated {path}")

    # Generate current score
    score_data = generate_score_history()
    current = score_data[-1] if score_data else {"score": 50}
    current_score = {
        "score": current["score"],
        "components": current.get("components", {}),
        "weights": {
            "power_baseload": 25,
            "gpu_spot_tightness": 15,
            "token_deflation": 15,
            "bandwidth_proxy": 10,
            "water_anomaly": 10,
            "labor_ops_ramp": 10,
            "shadow_price_spread": 10,
            "pue_cooling": 5,
        },
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    }
    with open(os.path.join(OUTPUT_DIR, "current_score.json"), "w") as f:
        json.dump(current_score, f, indent=2)
    print(f"Generated {os.path.join(OUTPUT_DIR, 'current_score.json')}")

    print("\nAll demo data generated successfully!")


if __name__ == "__main__":
    main()
