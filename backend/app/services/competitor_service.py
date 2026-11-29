"""
Competitor service - CRUD operations for competitors (teams, players).
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import and_
from app.db.models import Competitor
from app.schemas.base import CompetitorBase, CompetitorRead
from typing import List, Optional
from uuid import UUID


class CompetitorService:
    """Service for competitor operations."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, competitor_data: CompetitorBase) -> CompetitorRead:
        """Create a new competitor."""
        db_competitor = Competitor(
            sport_id=competitor_data.sport_id,
            league_id=competitor_data.league_id,
            name=competitor_data.name,
            country=competitor_data.country,
            external_id=competitor_data.external_id,
            metadata=competitor_data.metadata,
            is_active=competitor_data.is_active,
        )
        self.session.add(db_competitor)
        await self.session.flush()
        return CompetitorRead.model_validate(db_competitor)

    async def get_by_id(self, competitor_id: UUID) -> Optional[CompetitorRead]:
        """Get competitor by ID."""
        result = await self.session.execute(select(Competitor).where(Competitor.id == competitor_id))
        competitor = result.scalar_one_or_none()
        return CompetitorRead.model_validate(competitor) if competitor else None

    async def get_by_name_and_league(self, name: str, league_id: UUID) -> Optional[CompetitorRead]:
        """Get competitor by name and league."""
        result = await self.session.execute(
            select(Competitor).where(
                and_(Competitor.name == name, Competitor.league_id == league_id)
            )
        )
        competitor = result.scalar_one_or_none()
        return CompetitorRead.model_validate(competitor) if competitor else None

    async def list_by_league(
        self, league_id: UUID, is_active: Optional[bool] = None
    ) -> List[CompetitorRead]:
        """List competitors by league."""
        query = select(Competitor).where(Competitor.league_id == league_id)
        if is_active is not None:
            query = query.where(Competitor.is_active == is_active)
        result = await self.session.execute(query)
        competitors = result.scalars().all()
        return [CompetitorRead.model_validate(c) for c in competitors]

    async def list_by_sport(self, sport_id: int, is_active: Optional[bool] = None) -> List[CompetitorRead]:
        """List competitors by sport."""
        query = select(Competitor).where(Competitor.sport_id == sport_id)
        if is_active is not None:
            query = query.where(Competitor.is_active == is_active)
        result = await self.session.execute(query)
        competitors = result.scalars().all()
        return [CompetitorRead.model_validate(c) for c in competitors]

    async def update(self, competitor_id: UUID, competitor_data: CompetitorBase) -> Optional[CompetitorRead]:
        """Update a competitor."""
        result = await self.session.execute(select(Competitor).where(Competitor.id == competitor_id))
        competitor = result.scalar_one_or_none()
        if not competitor:
            return None

        competitor.name = competitor_data.name
        competitor.country = competitor_data.country
        competitor.external_id = competitor_data.external_id
        competitor.metadata = competitor_data.metadata
        competitor.is_active = competitor_data.is_active

        await self.session.flush()
        return CompetitorRead.model_validate(competitor)

    async def delete(self, competitor_id: UUID) -> bool:
        """Delete a competitor (soft delete)."""
        result = await self.session.execute(select(Competitor).where(Competitor.id == competitor_id))
        competitor = result.scalar_one_or_none()
        if not competitor:
            return False

        competitor.is_active = False
        await self.session.flush()
        return True

    async def commit(self):
        """Commit changes to database."""
        await self.session.commit()
