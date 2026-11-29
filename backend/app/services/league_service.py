"""
League service - CRUD operations for leagues.
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.db.models import League
from app.schemas.base import LeagueBase, LeagueRead
from typing import List, Optional
from uuid import UUID


class LeagueService:
    """Service for league operations."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, league_data: LeagueBase) -> LeagueRead:
        """Create a new league."""
        db_league = League(
            sport_id=league_data.sport_id,
            code=league_data.code,
            name=league_data.name,
            country=league_data.country,
            tier_level=league_data.tier_level,
            is_active=league_data.is_active,
            metadata=league_data.metadata,
        )
        self.session.add(db_league)
        await self.session.flush()
        return LeagueRead.model_validate(db_league)

    async def get_by_id(self, league_id: UUID) -> Optional[LeagueRead]:
        """Get league by ID."""
        result = await self.session.execute(select(League).where(League.id == league_id))
        league = result.scalar_one_or_none()
        return LeagueRead.model_validate(league) if league else None

    async def get_by_code(self, code: str) -> Optional[LeagueRead]:
        """Get league by code."""
        result = await self.session.execute(select(League).where(League.code == code))
        league = result.scalar_one_or_none()
        return LeagueRead.model_validate(league) if league else None

    async def list_by_sport(self, sport_id: int, is_active: Optional[bool] = None) -> List[LeagueRead]:
        """List leagues by sport."""
        query = select(League).where(League.sport_id == sport_id)
        if is_active is not None:
            query = query.where(League.is_active == is_active)
        result = await self.session.execute(query)
        leagues = result.scalars().all()
        return [LeagueRead.model_validate(l) for l in leagues]

    async def list_all(self, is_active: Optional[bool] = None) -> List[LeagueRead]:
        """List all leagues."""
        query = select(League)
        if is_active is not None:
            query = query.where(League.is_active == is_active)
        result = await self.session.execute(query)
        leagues = result.scalars().all()
        return [LeagueRead.model_validate(l) for l in leagues]

    async def update(self, league_id: UUID, league_data: LeagueBase) -> Optional[LeagueRead]:
        """Update a league."""
        result = await self.session.execute(select(League).where(League.id == league_id))
        league = result.scalar_one_or_none()
        if not league:
            return None

        league.code = league_data.code
        league.name = league_data.name
        league.country = league_data.country
        league.tier_level = league_data.tier_level
        league.is_active = league_data.is_active
        league.metadata = league_data.metadata

        await self.session.flush()
        return LeagueRead.model_validate(league)

    async def delete(self, league_id: UUID) -> bool:
        """Delete a league (soft delete)."""
        result = await self.session.execute(select(League).where(League.id == league_id))
        league = result.scalar_one_or_none()
        if not league:
            return False

        league.is_active = False
        await self.session.flush()
        return True

    async def commit(self):
        """Commit changes to database."""
        await self.session.commit()
