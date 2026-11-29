"""
Celery configuration for async tasks.
"""

from celery import Celery
from kombu import Exchange, Queue
import os

BROKER_URL = os.getenv("TASK_QUEUE_BROKER", "redis://localhost:6379/0")

app = Celery(
    "sports_betting_platform",
    broker=BROKER_URL,
    backend=BROKER_URL,
)

# Configuration
app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes hard limit
    task_soft_time_limit=25 * 60,  # 25 minutes soft limit
    worker_prefetch_multiplier=1,
    task_acks_late=True,
)

# Task routes
app.conf.task_routes = {
    "app.tasks.odds.*": {"queue": "odds"},
    "app.tasks.predictions.*": {"queue": "predictions"},
    "app.tasks.alerts.*": {"queue": "alerts"},
}

# Queues
app.conf.task_queues = (
    Queue("default", Exchange("tasks"), routing_key="tasks"),
    Queue("odds", Exchange("odds"), routing_key="odds.*"),
    Queue("predictions", Exchange("predictions"), routing_key="predictions.*"),
    Queue("alerts", Exchange("alerts"), routing_key="alerts.*"),
)

# Schedule for Celery Beat
app.conf.beat_schedule = {
    "fetch-odds-every-5-minutes": {
        "task": "app.tasks.odds.fetch_all_odds",
        "schedule": 5 * 60,  # 5 minutes
        "options": {"queue": "odds"},
    },
    "generate-predictions-hourly": {
        "task": "app.tasks.predictions.generate_predictions",
        "schedule": 60 * 60,  # 1 hour
        "options": {"queue": "predictions"},
    },
    "send-alerts-every-10-minutes": {
        "task": "app.tasks.alerts.send_ev_alerts",
        "schedule": 10 * 60,  # 10 minutes
        "options": {"queue": "alerts"},
    },
}
