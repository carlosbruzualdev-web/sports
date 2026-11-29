"""
Celery tasks for async operations.
"""

from app.celery_app import app
from app.db.database import async_session_maker
from app.services.external_api import TheOddsAPIClient, APISpectsClient
from sqlalchemy import select
from app.db.models import Event, OddsSnapshot, Bookmaker
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


@app.task(name="app.tasks.odds.fetch_all_odds")
def fetch_all_odds():
    """
    Fetch latest odds from The Odds API for all active sports.
    Runs every 5 minutes.
    """
    try:
        logger.info("Starting odds fetch task")
        odds_api = TheOddsAPIClient()

        # Get sports and fetch odds
        sports = odds_api.get_sports()
        if not sports:
            logger.warning("No sports available from The Odds API")
            return {"status": "failed", "message": "No sports"}

        total_odds = 0
        for sport in sports[:5]:  # Limit to 5 sports per run
            try:
                odds_data = odds_api.get_odds(sport["key"])
                if odds_data:
                    total_odds += len(odds_data)
                    # TODO: Store in database
                    logger.info(f"Fetched {len(odds_data)} odds for {sport['title']}")
            except Exception as e:
                logger.error(f"Error fetching odds for {sport.get('key')}: {e}")

        logger.info(f"Odds fetch completed: {total_odds} total odds")
        return {"status": "success", "odds_fetched": total_odds}

    except Exception as e:
        logger.error(f"Odds fetch task failed: {e}")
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
