"""
API v1 routes aggregator.
"""

from fastapi import APIRouter
from app.api.v1.routes import sports, leagues, competitors, events, predictions, backtest

# Create main router for v1 API
router = APIRouter(prefix="/v1")

# Include all route modules
router.include_router(sports.router)
router.include_router(leagues.router)
router.include_router(competitors.router)
router.include_router(events.router)
router.include_router(predictions.router)
router.include_router(backtest.router)

__all__ = ["router"]
