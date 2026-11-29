"""
Event service - CRUD operations for events (matches, games).
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import and_, or_
from app.db.models import Event
from app.schemas.base import EventBase, EventRead
from typing import List, Optional
from uuid import UUID
from datetime import datetime


class EventService:
    """Service for event operations."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, event_data: EventBase) -> EventRead:
        """Create a new event."""
        db_event = Event(
            league_id=event_data.league_id,
            sport_id=event_data.sport_id,
            home_competitor_id=event_data.home_competitor_id,
            away_competitor_id=event_data.away_competitor_id,
            scheduled_start=event_data.scheduled_start,
            is_live=event_data.is_live,
            status=event_data.status,
            final_result=event_data.final_result,
            event_metrics=event_data.event_metrics,
            metadata=event_data.metadata,
        )
        self.session.add(db_event)
        await self.session.flush()
        return EventRead.model_validate(db_event)

    async def get_by_id(self, event_id: UUID) -> Optional[EventRead]:
        """Get event by ID."""
        result = await self.session.execute(select(Event).where(Event.id == event_id))
        event = result.scalar_one_or_none()
        return EventRead.model_validate(event) if event else None

    async def list_by_league(self, league_id: UUID, limit: int = 100) -> List[EventRead]:
        """List events by league (most recent first)."""
        result = await self.session.execute(
            select(Event)
            .where(Event.league_id == league_id)
            .order_by(Event.scheduled_start.desc())
            .limit(limit)
        )
        events = result.scalars().all()
        return [EventRead.model_validate(e) for e in events]

    async def list_by_sport(self, sport_id: int, limit: int = 100) -> List[EventRead]:
        """List events by sport (most recent first)."""
        result = await self.session.execute(
            select(Event)
            .where(Event.sport_id == sport_id)
            .order_by(Event.scheduled_start.desc())
            .limit(limit)
        )
        events = result.scalars().all()
        return [EventRead.model_validate(e) for e in events]

    async def list_by_status(self, status: str, limit: int = 100) -> List[EventRead]:
        """List events by status (scheduled, live, completed, etc.)."""
        result = await self.session.execute(
            select(Event)
            .where(Event.status == status)
            .order_by(Event.scheduled_start.desc())
            .limit(limit)
        )
        events = result.scalars().all()
        return [EventRead.model_validate(e) for e in events]

    async def list_live(self) -> List[EventRead]:
        """List all live events."""
        result = await self.session.execute(
            select(Event)
            .where(Event.is_live == True)
            .order_by(Event.scheduled_start.desc())
        )
        events = result.scalars().all()
        return [EventRead.model_validate(e) for e in events]

    async def list_upcoming(self, limit: int = 50) -> List[EventRead]:
        """List upcoming events (not yet started)."""
        now = datetime.utcnow()
        result = await self.session.execute(
            select(Event)
            .where(
                and_(
                    Event.status == "scheduled",
                    Event.scheduled_start > now,
                )
            )
            .order_by(Event.scheduled_start.asc())
            .limit(limit)
        )
        events = result.scalars().all()
        return [EventRead.model_validate(e) for e in events]

    async def list_between_dates(
        self, start_date: datetime, end_date: datetime, limit: int = 100
    ) -> List[EventRead]:
        """List events between two dates."""
        result = await self.session.execute(
            select(Event)
            .where(
                and_(
                    Event.scheduled_start >= start_date,
                    Event.scheduled_start <= end_date,
                )
            )
            .order_by(Event.scheduled_start.asc())
            .limit(limit)
        )
        events = result.scalars().all()
        return [EventRead.model_validate(e) for e in events]

    async def update(self, event_id: UUID, event_data: EventBase) -> Optional[EventRead]:
        """Update an event."""
        result = await self.session.execute(select(Event).where(Event.id == event_id))
        event = result.scalar_one_or_none()
        if not event:
            return None

        event.status = event_data.status
        event.is_live = event_data.is_live
        event.final_result = event_data.final_result
        event.event_metrics = event_data.event_metrics
        event.metadata = event_data.metadata

        await self.session.flush()
        return EventRead.model_validate(event)

    async def update_result(self, event_id: UUID, final_result: dict, status: str = "completed") -> Optional[EventRead]:
        """Update event result and status."""
        result = await self.session.execute(select(Event).where(Event.id == event_id))
        event = result.scalar_one_or_none()
        if not event:
            return None

        event.final_result = final_result
        event.status = status
        event.is_live = False

        await self.session.flush()
        return EventRead.model_validate(event)

    async def mark_as_live(self, event_id: UUID) -> Optional[EventRead]:
        """Mark event as live."""
        result = await self.session.execute(select(Event).where(Event.id == event_id))
        event = result.scalar_one_or_none()
        if not event:
            return None

        event.is_live = True
        event.status = "live"

        await self.session.flush()
        return EventRead.model_validate(event)

    async def delete(self, event_id: UUID) -> bool:
        """Delete an event (mark as cancelled)."""
        result = await self.session.execute(select(Event).where(Event.id == event_id))
        event = result.scalar_one_or_none()
        if not event:
            return False

        event.status = "cancelled"
        await self.session.flush()
        return True

    async def commit(self):
        """Commit changes to database."""
        await self.session.commit()
