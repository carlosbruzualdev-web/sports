"""
API routes for events (matches, games).
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.database import get_session
from app.services.event_service import EventService
from app.schemas.base import EventBase, EventRead
from typing import List
from uuid import UUID
from datetime import datetime

router = APIRouter(prefix="/events", tags=["Events"])


@router.get("", response_model=List[EventRead])
async def list_events(
    league_id: UUID | None = None,
    sport_id: int | None = None,
    status_filter: str | None = Query(None, alias="status"),
    limit: int = Query(50, ge=1, le=500),
    session: AsyncSession = Depends(get_session),
):
    """
    List events.

    Optional query parameters:
    - league_id: Filter by league
    - sport_id: Filter by sport
    - status: Filter by status (scheduled, live, completed, cancelled, postponed)
    - limit: Max results (1-500, default 50)
    """
    service = EventService(session)
    if league_id:
        events = await service.list_by_league(league_id, limit=limit)
    elif sport_id:
        events = await service.list_by_sport(sport_id, limit=limit)
    elif status_filter:
        events = await service.list_by_status(status_filter, limit=limit)
    else:
        # Default: list upcoming events
        events = await service.list_upcoming(limit=limit)
    return events


@router.get("/upcoming", response_model=List[EventRead])
async def list_upcoming_events(
    limit: int = Query(50, ge=1, le=500),
    session: AsyncSession = Depends(get_session),
):
    """List upcoming events (not yet started)."""
    service = EventService(session)
    events = await service.list_upcoming(limit=limit)
    return events


@router.get("/live", response_model=List[EventRead])
async def list_live_events(
    session: AsyncSession = Depends(get_session),
):
    """List all live events."""
    service = EventService(session)
    events = await service.list_live()
    return events


@router.get("/{event_id}", response_model=EventRead)
async def get_event(
    event_id: UUID,
    session: AsyncSession = Depends(get_session),
):
    """Get a specific event by ID."""
    service = EventService(session)
    event = await service.get_by_id(event_id)
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    return event


@router.post("", response_model=EventRead, status_code=status.HTTP_201_CREATED)
async def create_event(
    event_data: EventBase,
    session: AsyncSession = Depends(get_session),
):
    """Create a new event."""
    service = EventService(session)
    try:
        new_event = await service.create(event_data)
        await service.commit()
        return new_event
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error creating event: {str(e)}",
        )


@router.put("/{event_id}", response_model=EventRead)
async def update_event(
    event_id: UUID,
    event_data: EventBase,
    session: AsyncSession = Depends(get_session),
):
    """Update an event."""
    service = EventService(session)
    updated_event = await service.update(event_id, event_data)
    if not updated_event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    await service.commit()
    return updated_event


@router.patch("/{event_id}/result", response_model=EventRead)
async def update_event_result(
    event_id: UUID,
    final_result: dict,
    status_update: str = Query("completed"),
    session: AsyncSession = Depends(get_session),
):
    """Update event result and status."""
    service = EventService(session)
    updated_event = await service.update_result(event_id, final_result, status=status_update)
    if not updated_event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    await service.commit()
    return updated_event


@router.patch("/{event_id}/mark-live", response_model=EventRead)
async def mark_event_live(
    event_id: UUID,
    session: AsyncSession = Depends(get_session),
):
    """Mark event as live."""
    service = EventService(session)
    updated_event = await service.mark_as_live(event_id)
    if not updated_event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    await service.commit()
    return updated_event


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_event(
    event_id: UUID,
    session: AsyncSession = Depends(get_session),
):
    """Delete an event (mark as cancelled)."""
    service = EventService(session)
    deleted = await service.delete(event_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Event not found")
    await service.commit()
    return None
