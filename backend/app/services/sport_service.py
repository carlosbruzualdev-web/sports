"""
Sport service - CRUD operations for sports.
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.db.models import Sport
from app.schemas.base import SportBase, SportRead
from typing import List, Optional


class SportService:
    """Service for sport operations."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, sport_data: SportBase) -> SportRead:
        """Create a new sport."""
        db_sport = Sport(
            code=sport_data.code,
            name=sport_data.name,
            description=sport_data.description,
            outcome_format=sport_data.outcome_format,
            is_active=sport_data.is_active,
        )
        self.session.add(db_sport)
        await self.session.flush()
        return SportRead.model_validate(db_sport)

    async def get_by_id(self, sport_id: int) -> Optional[SportRead]:
        """Get sport by ID."""
        result = await self.session.execute(select(Sport).where(Sport.id == sport_id))
        sport = result.scalar_one_or_none()
        return SportRead.model_validate(sport) if sport else None

    async def get_by_code(self, code: str) -> Optional[SportRead]:
        """Get sport by code."""
        result = await self.session.execute(select(Sport).where(Sport.code == code))
        sport = result.scalar_one_or_none()
        return SportRead.model_validate(sport) if sport else None

    async def list_all(self, is_active: Optional[bool] = None) -> List[SportRead]:
        """List all sports."""
        query = select(Sport)
        if is_active is not None:
            query = query.where(Sport.is_active == is_active)
        result = await self.session.execute(query)
        sports = result.scalars().all()
        return [SportRead.model_validate(s) for s in sports]

    async def update(self, sport_id: int, sport_data: SportBase) -> Optional[SportRead]:
        """Update a sport."""
        result = await self.session.execute(select(Sport).where(Sport.id == sport_id))
        sport = result.scalar_one_or_none()
        if not sport:
            return None

        sport.code = sport_data.code
        sport.name = sport_data.name
        sport.description = sport_data.description
        sport.outcome_format = sport_data.outcome_format
        sport.is_active = sport_data.is_active

        await self.session.flush()
        return SportRead.model_validate(sport)

    async def delete(self, sport_id: int) -> bool:
        """Delete a sport (soft delete via is_active)."""
        result = await self.session.execute(select(Sport).where(Sport.id == sport_id))
        sport = result.scalar_one_or_none()
        if not sport:
            return False

        sport.is_active = False
        await self.session.flush()
        return True

    async def commit(self):
        """Commit changes to database."""
        await self.session.commit()
