"""
Celery tasks for async operations.
"""

from app.celery_app import app
from app.db.database import async_session_maker
from app.services.external_api import KalshiClient, PolymarketClient
from sqlalchemy import select
from app.db.models import Event, OddsSnapshot, Bookmaker
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


@app.task(name="app.tasks.odds.fetch_kalshi_markets")
def fetch_kalshi_markets():
    """
    Fetch latest markets from Kalshi.
    Runs every 5 minutes.
    """
    try:
        logger.info("Starting Kalshi markets fetch task")
        kalshi = KalshiClient()

        markets = kalshi.get_markets(limit=100)
        if not markets:
            logger.warning("No markets available from Kalshi")
            return {"status": "failed", "message": "No markets"}

        logger.info(f"Fetched {len(markets)} markets from Kalshi")
        return {"status": "success", "markets_fetched": len(markets)}

    except Exception as e:
        logger.error(f"Kalshi markets fetch task failed: {e}")
        return {"status": "failed", "error": str(e)}


@app.task(name="app.tasks.odds.fetch_polymarket_markets")
def fetch_polymarket_markets():
    """
    Fetch latest markets from Polymarket.
    Runs every 5 minutes.
    """
    try:
        logger.info("Starting Polymarket markets fetch task")
        polymarket = PolymarketClient()

        markets = polymarket.get_markets(limit=100)
        if not markets:
            logger.warning("No markets available from Polymarket")
            return {"status": "failed", "message": "No markets"}

        logger.info(f"Fetched {len(markets)} markets from Polymarket")
        return {"status": "success", "markets_fetched": len(markets)}

    except Exception as e:
        logger.error(f"Polymarket markets fetch task failed: {e}")
        return {"status": "failed", "error": str(e)}


@app.task(name="app.tasks.predictions.generate_predictions")
def generate_predictions():
    """
    Generate predictions for upcoming events.
    Runs hourly.
    """
    try:
        logger.info("Starting prediction generation task")

        # TODO: Fetch upcoming events
        # TODO: Run models for each event
        # TODO: Store predictions in database

        logger.info("Prediction generation completed")
        return {"status": "success", "predictions_generated": 0}

    except Exception as e:
        logger.error(f"Prediction generation task failed: {e}")
        return {"status": "failed", "error": str(e)}


@app.task(name="app.tasks.alerts.send_ev_alerts")
def send_ev_alerts():
    """
    Find EV+ opportunities and send alerts.
    Runs every 10 minutes.
    """
    try:
        logger.info("Starting EV+ alert task")

        # TODO: Query recent predictions with EV > threshold
        # TODO: Send email alerts
        # TODO: Log alert activity

        logger.info("EV+ alert task completed")
        return {"status": "success", "alerts_sent": 0}

    except Exception as e:
        logger.error(f"EV+ alert task failed: {e}")
        return {"status": "failed", "error": str(e)}


@app.task(name="app.tasks.alerts.send_backtest_notification")
def send_backtest_notification(backtest_id: str, final_roi: float, win_rate: float):
    """
    Send notification when backtest completes.
    """
    try:
        logger.info(f"Sending backtest notification for {backtest_id}")
        # TODO: Send email with results
        return {"status": "success"}
    except Exception as e:
        logger.error(f"Failed to send backtest notification: {e}")
        return {"status": "failed", "error": str(e)}
