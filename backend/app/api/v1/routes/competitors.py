"""
API routes for competitors (teams, players).
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.database import get_session
from app.services.competitor_service import CompetitorService
from app.schemas.base import CompetitorBase, CompetitorRead
from typing import List
from uuid import UUID

router = APIRouter(prefix="/competitors", tags=["Competitors"])


@router.get("", response_model=List[CompetitorRead])
async def list_competitors(
    league_id: UUID | None = None,
    sport_id: int | None = None,
    is_active: bool | None = None,
    session: AsyncSession = Depends(get_session),
):
    """
    List competitors.

    Optional query parameters:
    - league_id: Filter by league
    - sport_id: Filter by sport
    - is_active: Filter by active status
    """
    service = CompetitorService(session)
    if league_id:
        competitors = await service.list_by_league(league_id, is_active=is_active)
    elif sport_id:
        competitors = await service.list_by_sport(sport_id, is_active=is_active)
    else:
        # Default: list all active competitors
        competitors = await service.list_by_sport(1, is_active=is_active if is_active is not None else True)
    return competitors


@router.get("/{competitor_id}", response_model=CompetitorRead)
async def get_competitor(
    competitor_id: UUID,
    session: AsyncSession = Depends(get_session),
):
    """Get a specific competitor by ID."""
    service = CompetitorService(session)
    competitor = await service.get_by_id(competitor_id)
    if not competitor:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Competitor not found")
    return competitor


@router.post("", response_model=CompetitorRead, status_code=status.HTTP_201_CREATED)
async def create_competitor(
    competitor_data: CompetitorBase,
    session: AsyncSession = Depends(get_session),
):
    """Create a new competitor."""
    service = CompetitorService(session)
    try:
        new_competitor = await service.create(competitor_data)
        await service.commit()
        return new_competitor
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error creating competitor: {str(e)}",
        )


@router.put("/{competitor_id}", response_model=CompetitorRead)
async def update_competitor(
    competitor_id: UUID,
    competitor_data: CompetitorBase,
    session: AsyncSession = Depends(get_session),
):
    """Update a competitor."""
    service = CompetitorService(session)
    updated_competitor = await service.update(competitor_id, competitor_data)
    if not updated_competitor:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Competitor not found")
    await service.commit()
    return updated_competitor


@router.delete("/{competitor_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_competitor(
    competitor_id: UUID,
    session: AsyncSession = Depends(get_session),
):
    """Delete a competitor (soft delete)."""
    service = CompetitorService(session)
    deleted = await service.delete(competitor_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Competitor not found")
    await service.commit()
    return None
