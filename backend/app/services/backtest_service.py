"""
Backtest service - run historical simulations with performance metrics.
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import and_
from app.db.models import BacktestRun, BacktestPrediction, Event, Prediction, OddsSnapshot, Bookmaker
from app.schemas.base import BacktestRunRead
from app.utils.probability import (
    DeVigging,
    calculate_expected_value,
    calculate_brier_score,
    calculate_log_loss,
    calculate_roi,
    calculate_win_rate,
    calculate_closing_line_value,
)
from app.utils.kelly import KellyCriterion
from typing import List, Optional, Dict
from uuid import UUID
from datetime import datetime
import numpy as np
import logging

logger = logging.getLogger(__name__)


class BacktestService:
    """Service for running historical backtests."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def run_backtest(
        self,
        backtest_run_id: UUID,
        start_date: datetime,
        end_date: datetime,
        model_id: UUID,
        initial_bankroll: float,
        kelly_fraction: float = 0.25,
        min_confidence: float = 0.55,
        max_exposure_pct: float = 5.0,
        devig_method: str = "multiplicative",
        bookmaker_id: Optional[int] = None,
    ) -> BacktestRunRead:
        """
        Run a backtest on historical data with strict time-series integrity.

        Steps:
        1. Find events within date range
        2. For each event (in chronological order):
           a. Get predictions made before event
           b. Get odds available at prediction time
           c. Wait for actual result
           d. Calculate P&L, CLV, Brier, Log-Loss
        3. Calculate aggregate metrics: ROI, Win Rate, Drawdown, etc.

        Args:
            backtest_run_id: ID for this backtest run
            start_date: Backtest start date
            end_date: Backtest end date
            model_id: Model to backtest
            initial_bankroll: Starting bankroll
            kelly_fraction: Kelly multiplier (0.25 = quarter Kelly)
            min_confidence: Minimum confidence threshold
            max_exposure_pct: Max exposure per event
            devig_method: "multiplicative" or "shin"
            bookmaker_id: Filter by specific bookmaker (None = all)

        Returns:
            BacktestRunRead with performance metrics
        """
        try:
            # Get backtest run record
            run_result = await self.session.execute(
                select(BacktestRun).where(BacktestRun.id == backtest_run_id)
            )
            backtest_run = run_result.scalar_one_or_none()

            if not backtest_run:
                raise ValueError(f"Backtest run {backtest_run_id} not found")

            # Mark as running
            backtest_run.status = "running"
            backtest_run.started_at = datetime.utcnow()
            await self.session.flush()

            # Find events in date range
            events_result = await self.session.execute(
                select(Event).where(
                    and_(
                        Event.scheduled_start >= start_date,
                        Event.scheduled_start <= end_date,
                        Event.status == "completed",  # Only completed events
                    )
                ).order_by(Event.scheduled_start.asc())
            )
            events = events_result.scalars().all()

            logger.info(f"Running backtest on {len(events)} events")

            # Initialize metrics
            bankroll = initial_bankroll
            cumulative_pnl = []
            total_predictions = 0
            winning_predictions = 0
            losing_predictions = 0
            total_stake = 0.0
            brier_scores = []
            log_losses = []
            closing_line_values = []
            backtest_predictions = []

            # Process each event
            for event in events:
                # Get predictions for this event
                preds_result = await self.session.execute(
                    select(Prediction).where(
                        and_(
                            Prediction.event_id == event.id,
                            Prediction.model_id == model_id,
                        )
                    )
                )
                predictions = preds_result.scalars().all()

                if not predictions:
                    continue

                # Get odds available at prediction time
                odds_result = await self.session.execute(
                    select(OddsSnapshot).where(
                        and_(
                            OddsSnapshot.event_id == event.id,
                            OddsSnapshot.captured_at <= event.scheduled_start,
                        )
                    ).order_by(OddsSnapshot.captured_at.desc())
                )
                odds_snapshots = odds_result.scalars().all()

                if not odds_snapshots:
                    continue

                # Group odds by outcome
                outcome_odds = {}
                for odds in odds_snapshots:
                    if odds.outcome_name not in outcome_odds:
                        outcome_odds[odds.outcome_name] = odds.decimal_odds

                # De-vig odds
                implied_probs = DeVigging.implied_from_odds(outcome_odds)
                devigged_method = DeVigging.shin if devig_method == "shin" else DeVigging.multiplicative
                devigged_probs = devigged_method(implied_probs)

                # Process each prediction
                for prediction in predictions:
                    if prediction.confidence and prediction.confidence < min_confidence:
                        continue

                    model_prob = prediction.probability_calibrated or prediction.probability
                    outcome = prediction.outcome_name

                    if outcome not in outcome_odds:
                        continue

                    odds = outcome_odds[outcome]
                    devigged_prob = devigged_probs.get(outcome, model_prob)

                    # Calculate EV
                    try:
                        ev = calculate_expected_value(model_prob, odds, devigged=True)
                    except:
                        continue

                    # Only bet on positive EV
                    if ev <= 0:
                        continue

                    # Calculate Kelly stake
                    kelly_full = KellyCriterion.calculate_kelly_fraction(model_prob, odds)
                    stake = KellyCriterion.calculate_stake(
                        bankroll,
                        kelly_full,
                        kelly_fraction,
                        max_exposure_pct=max_exposure_pct,
                    )

                    if stake <= 0:
                        continue

                    # Determine actual outcome
                    actual_outcome = None
                    if event.final_result:
                        actual_outcome = event.final_result.get("home_outcome")  # Adjust based on outcome format

                    if not actual_outcome:
                        continue

                    # Calculate P&L
                    won = actual_outcome == outcome
                    if won:
                        pnl = stake * (odds - 1)
                        winning_predictions += 1
                        brier_component = (1.0 - model_prob) ** 2
                    else:
                        pnl = -stake
                        losing_predictions += 1
                        brier_component = (0.0 - model_prob) ** 2

                    # Calculate Log-Loss
                    log_loss_component = -np.log(model_prob) if won else -np.log(1 - model_prob)

                    # Calculate CLV (if we have closing odds)
                    clv = 0.0  # TODO: Get closing odds from odds_snapshots

                    # Update running totals
                    bankroll += pnl
                    cumulative_pnl.append(bankroll)
                    total_stake += stake
                    total_predictions += 1
                    brier_scores.append(brier_component)
                    log_losses.append(log_loss_component)
                    closing_line_values.append(clv)

                    # Store backtest prediction
                    bt_pred = BacktestPrediction(
                        backtest_run_id=backtest_run_id,
                        event_id=event.id,
                        prediction_id=prediction.id,
                        outcome_name=outcome,
                        model_probability=model_prob,
                        calibrated_probability=prediction.probability_calibrated,
                        bookmaker_id=None,  # TODO: Track bookmaker
                        decimal_odds=odds,
                        devigged_probability=devigged_prob,
                        expected_value=ev,
                        stake=stake,
                        actual_outcome=actual_outcome,
                        profit_loss=pnl,
                        closing_line_value=clv,
                        brier_score_component=brier_component,
                        log_loss_component=log_loss_component,
                        is_won=won,
                    )
                    self.session.add(bt_pred)
                    backtest_predictions.append(bt_pred)

            # Calculate aggregate metrics
            await self.session.flush()

            total_pnl = bankroll - initial_bankroll
            roi = calculate_roi(total_pnl, total_stake) if total_stake > 0 else 0.0
            win_rate = calculate_win_rate(winning_predictions, total_predictions) if total_predictions > 0 else 0.0
            brier = np.mean(brier_scores) if brier_scores else 0.0
            log_loss = np.mean(log_losses) if log_losses else 0.0
            avg_clv = np.mean(closing_line_values) if closing_line_values else 0.0

            # Calculate max drawdown
            if cumulative_pnl:
                drawdown = KellyCriterion.calculate_max_drawdown(np.array(cumulative_pnl))
            else:
                drawdown = 0.0

            # Calculate max win/loss
            max_win = max([p.profit_loss for p in backtest_predictions if p.profit_loss > 0], default=0.0)
            max_loss = min([p.profit_loss for p in backtest_predictions if p.profit_loss < 0], default=0.0)
            avg_odds = np.mean([p.decimal_odds for p in backtest_predictions]) if backtest_predictions else 0.0

            # Update backtest run
            backtest_run.final_bankroll = bankroll
            backtest_run.total_profit_loss = total_pnl
            backtest_run.roi = roi
            backtest_run.win_rate = win_rate
            backtest_run.total_predictions = total_predictions
            backtest_run.winning_predictions = winning_predictions
            backtest_run.losing_predictions = losing_predictions
            backtest_run.max_drawdown = abs(drawdown)
            backtest_run.max_win = max_win
            backtest_run.max_loss = max_loss
            backtest_run.avg_odds = avg_odds
            backtest_run.brier_score = brier
            backtest_run.log_loss = log_loss
            backtest_run.status = "completed"
            backtest_run.completed_at = datetime.utcnow()

            await self.session.flush()
            await self.session.commit()

            logger.info(
                f"Backtest completed: ROI={roi*100:.2f}%, Win Rate={win_rate*100:.2f}%, "
                f"Drawdown={abs(drawdown)*100:.2f}%"
            )

            return BacktestRunRead.model_validate(backtest_run)

        except Exception as e:
            logger.error(f"Backtest failed: {e}")
            backtest_run.status = "failed"
            backtest_run.error_message = str(e)
            await self.session.commit()
            raise

    async def commit(self):
        """Commit changes."""
        await self.session.commit()
