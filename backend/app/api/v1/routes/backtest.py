"""
API routes for backtesting.
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.database import get_session
from app.services.backtest_service import BacktestService
from app.schemas.base import BacktestRunRead, BacktestRunCreate
from typing import List
from uuid import UUID
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/backtest", tags=["Backtesting"])


@router.post("/runs", response_model=BacktestRunRead, status_code=status.HTTP_201_CREATED)
async def create_backtest_run(
    backtest_data: BacktestRunCreate,
    session: AsyncSession = Depends(get_session),
):
    """
    Create and run a backtest.

    Args:
        backtest_data:
            - name: Display name for backtest
            - model_id: Model to backtest
            - start_date: Start date for historical data
            - end_date: End date for historical data
            - initial_bankroll: Starting bankroll
            - kelly_fraction: Kelly multiplier (0.25 = quarter Kelly)
            - devig_method: "multiplicative" or "shin"
            - min_confidence: Minimum confidence threshold
            - max_exposure_pct: Max exposure per event
    """
    service = BacktestService(session)

    try:
        # Create backtest run record
        from app.db.models import BacktestRun
        import uuid as uuid_lib

        backtest_run = BacktestRun(
            id=uuid_lib.uuid4(),
            name=backtest_data.name,
            model_id=backtest_data.model_id,
            start_date=backtest_data.start_date,
            end_date=backtest_data.end_date,
            initial_bankroll=backtest_data.initial_bankroll,
            kelly_fraction=backtest_data.kelly_fraction or 0.25,
            devig_method=backtest_data.devig_method or "multiplicative",
            min_confidence=backtest_data.min_confidence or 0.55,
            max_exposure_pct=backtest_data.max_exposure_pct or 5.0,
            status="pending",
            metadata=backtest_data.metadata or {},
        )
        session.add(backtest_run)
        await session.flush()

        # Run backtest
        result = await service.run_backtest(
            backtest_run_id=backtest_run.id,
            start_date=backtest_data.start_date,
            end_date=backtest_data.end_date,
            model_id=backtest_data.model_id,
            initial_bankroll=backtest_data.initial_bankroll,
            kelly_fraction=backtest_data.kelly_fraction or 0.25,
            min_confidence=backtest_data.min_confidence or 0.55,
            max_exposure_pct=backtest_data.max_exposure_pct or 5.0,
            devig_method=backtest_data.devig_method or "multiplicative",
        )

        return result

    except Exception as e:
        logger.error(f"Error creating backtest: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error running backtest: {str(e)}",
        )


@router.get("/runs/{backtest_id}", response_model=BacktestRunRead)
async def get_backtest_run(
    backtest_id: UUID,
    session: AsyncSession = Depends(get_session),
):
    """Get backtest run details and metrics."""
    from sqlalchemy.future import select
    from app.db.models import BacktestRun

    result = await session.execute(select(BacktestRun).where(BacktestRun.id == backtest_id))
    backtest_run = result.scalar_one_or_none()

    if not backtest_run:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Backtest not found")

    return BacktestRunRead.model_validate(backtest_run)


@router.get("/runs", response_model=List[BacktestRunRead])
async def list_backtest_runs(
    model_id: UUID | None = None,
    status_filter: str | None = Query(None, alias="status"),
    limit: int = Query(50, ge=1, le=500),
    session: AsyncSession = Depends(get_session),
):
    """
    List backtest runs.

    Optional query parameters:
    - model_id: Filter by model
    - status: Filter by status (pending, running, completed, failed)
    - limit: Max results
    """
    from sqlalchemy.future import select
    from app.db.models import BacktestRun
    from sqlalchemy import and_, or_

    query = select(BacktestRun).order_by(BacktestRun.created_at.desc())

    if model_id:
        query = query.where(BacktestRun.model_id == model_id)

    if status_filter:
        query = query.where(BacktestRun.status == status_filter)

    query = query.limit(limit)

    result = await session.execute(query)
    backtest_runs = result.scalars().all()

    return [BacktestRunRead.model_validate(b) for b in backtest_runs]
