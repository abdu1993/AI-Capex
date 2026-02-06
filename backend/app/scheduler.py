"""Scheduled data ingestion and alert processing.

Runs connectors on their configured cadence and triggers
alert evaluation after each ingestion cycle.
"""
import asyncio
import logging

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.database import SessionLocal
from app.connectors.eia_power import EIAPowerConnector
from app.connectors.cloudflare_radar import CloudflareRadarConnector
from app.connectors.token_pricing import TokenPricingConnector
from app.connectors.gpu_spot import GPUSpotConnector
from app.alerts.engine import run_all_alerts
from app.scoring.engine import compute_composite_score

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


async def run_connector(connector_class):
    db = SessionLocal()
    try:
        connector = connector_class(db)
        count = await connector.run()
        await connector.close()
        logger.info(f"{connector.name}: ingested {count} datapoints")
    except Exception as e:
        logger.error(f"{connector_class.__name__} failed: {e}")
    finally:
        db.close()


async def run_eia():
    await run_connector(EIAPowerConnector)


async def run_cloudflare():
    await run_connector(CloudflareRadarConnector)


async def run_token_pricing():
    await run_connector(TokenPricingConnector)


async def run_gpu_spot():
    await run_connector(GPUSpotConnector)


async def run_alerts_and_score():
    db = SessionLocal()
    try:
        alerts = run_all_alerts(db)
        if alerts:
            logger.info(f"Triggered {len(alerts)} alerts")
        score = compute_composite_score(db)
        logger.info(f"Utilization Confidence Score: {score['score']}")
    except Exception as e:
        logger.error(f"Alert/score computation failed: {e}")
    finally:
        db.close()


def start_scheduler():
    # EIA: hourly
    scheduler.add_job(run_eia, "interval", hours=1, id="eia_power")
    # Cloudflare: every 6 hours
    scheduler.add_job(run_cloudflare, "interval", hours=6, id="cloudflare_radar")
    # Token pricing: daily
    scheduler.add_job(run_token_pricing, "interval", hours=24, id="token_pricing")
    # GPU spot: every 15 minutes
    scheduler.add_job(run_gpu_spot, "interval", minutes=15, id="gpu_spot")
    # Alerts and score: every 30 minutes
    scheduler.add_job(run_alerts_and_score, "interval", minutes=30, id="alerts_score")

    scheduler.start()
    logger.info("Scheduler started with all connector jobs")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    start_scheduler()
    asyncio.get_event_loop().run_forever()
