"""
API routes for leagues.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.database import get_session
from app.services.league_service import LeagueService
from app.schemas.base import LeagueBase, LeagueRead
from typing import List
from uuid import UUID

router = APIRouter(prefix="/leagues", tags=["Leagues"])


@router.get("", response_model=List[LeagueRead])
async def list_leagues(
    sport_id: int | None = None,
    is_active: bool | None = None,
    session: AsyncSession = Depends(get_session),
):
    """
    List leagues.

    Optional query parameters:
    - sport_id: Filter by sport
    - is_active: Filter by active status
    """
    service = LeagueService(session)
    if sport_id:
        leagues = await service.list_by_sport(sport_id, is_active=is_active)
    else:
        leagues = await service.list_all(is_active=is_active)
    return leagues


@router.get("/{league_id}", response_model=LeagueRead)
async def get_league(
    league_id: UUID,
    session: AsyncSession = Depends(get_session),
):
    """Get a specific league by ID."""
    service = LeagueService(session)
    league = await service.get_by_id(league_id)
    if not league:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="League not found")
    return league


@router.get("/code/{code}", response_model=LeagueRead)
async def get_league_by_code(
    code: str,
    session: AsyncSession = Depends(get_session),
):
    """Get a league by code."""
    service = LeagueService(session)
    league = await service.get_by_code(code)
    if not league:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="League not found")
    return league


@router.post("", response_model=LeagueRead, status_code=status.HTTP_201_CREATED)
async def create_league(
    league_data: LeagueBase,
    session: AsyncSession = Depends(get_session),
):
    """Create a new league."""
    service = LeagueService(session)
    try:
        new_league = await service.create(league_data)
        await service.commit()
        return new_league
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error creating league: {str(e)}",
        )


@router.put("/{league_id}", response_model=LeagueRead)
async def update_league(
    league_id: UUID,
    league_data: LeagueBase,
    session: AsyncSession = Depends(get_session),
):
    """Update a league."""
    service = LeagueService(session)
    updated_league = await service.update(league_id, league_data)
    if not updated_league:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="League not found")
    await service.commit()
    return updated_league


@router.delete("/{league_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_league(
    league_id: UUID,
    session: AsyncSession = Depends(get_session),
):
    """Delete a league (soft delete)."""
    service = LeagueService(session)
    deleted = await service.delete(league_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="League not found")
    await service.commit()
    return None
