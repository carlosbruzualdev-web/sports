"""
API routes for sports.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.database import get_session
from app.services.sport_service import SportService
from app.schemas.base import SportBase, SportRead
from typing import List

router = APIRouter(prefix="/sports", tags=["Sports"])


@router.get("", response_model=List[SportRead])
async def list_sports(
    is_active: bool | None = None,
    session: AsyncSession = Depends(get_session),
):
    """
    List all sports.

    Optional query parameters:
    - is_active: Filter by active status (true/false)
    """
    service = SportService(session)
    sports = await service.list_all(is_active=is_active)
    return sports


@router.get("/{sport_id}", response_model=SportRead)
async def get_sport(
    sport_id: int,
    session: AsyncSession = Depends(get_session),
):
    """Get a specific sport by ID."""
    service = SportService(session)
    sport = await service.get_by_id(sport_id)
    if not sport:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sport not found")
    return sport


@router.get("/code/{code}", response_model=SportRead)
async def get_sport_by_code(
    code: str,
    session: AsyncSession = Depends(get_session),
):
    """Get a specific sport by code (e.g., 'football', 'basketball')."""
    service = SportService(session)
    sport = await service.get_by_code(code)
    if not sport:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sport not found")
    return sport


@router.post("", response_model=SportRead, status_code=status.HTTP_201_CREATED)
async def create_sport(
    sport_data: SportBase,
    session: AsyncSession = Depends(get_session),
):
    """Create a new sport."""
    service = SportService(session)
    try:
        new_sport = await service.create(sport_data)
        await service.commit()
        return new_sport
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error creating sport: {str(e)}",
        )


@router.put("/{sport_id}", response_model=SportRead)
async def update_sport(
    sport_id: int,
    sport_data: SportBase,
    session: AsyncSession = Depends(get_session),
):
    """Update a sport."""
    service = SportService(session)
    updated_sport = await service.update(sport_id, sport_data)
    if not updated_sport:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sport not found")
    await service.commit()
    return updated_sport


@router.delete("/{sport_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_sport(
    sport_id: int,
    session: AsyncSession = Depends(get_session),
):
    """Delete a sport (soft delete)."""
    service = SportService(session)
    deleted = await service.delete(sport_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sport not found")
    await service.commit()
    return None
