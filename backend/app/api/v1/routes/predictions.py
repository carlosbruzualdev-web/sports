"""
API routes for predictions.
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.database import get_session
from app.services.prediction_service import PredictionService
from app.schemas.base import PredictionRead
from typing import List
from uuid import UUID

router = APIRouter(prefix="/predictions", tags=["Predictions"])


@router.get("", response_model=List[PredictionRead])
async def list_predictions(
    event_id: UUID | None = None,
    model_id: UUID | None = None,
    limit: int = Query(50, ge=1, le=500),
    session: AsyncSession = Depends(get_session),
):
    """
    List predictions.

    Optional query parameters:
    - event_id: Filter by event
    - model_id: Filter by model
    - limit: Max results
    """
    service = PredictionService(session)

    # TODO: Implement filtered list in service
    if event_id:
        predictions = await service.get_predictions_for_event(event_id)
    else:
        predictions = []

    return predictions[:limit]


@router.get("/{event_id}/ev-opportunities")
async def find_ev_opportunities(
    event_id: UUID,
    min_ev: float = Query(0.05, ge=0, le=1),
    session: AsyncSession = Depends(get_session),
):
    """
    Find EV+ opportunities for an event.

    Returns bets with positive expected value across all bookmakers.

    Query parameters:
    - min_ev: Minimum EV threshold (default 0.05 = 5%)
    """
    service = PredictionService(session)
    opportunities = await service.find_ev_opportunities(event_id, min_ev=min_ev)
    return {
        "event_id": event_id,
        "opportunities": opportunities,
        "count": len(opportunities),
    }
