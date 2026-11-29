"""
Prediction service - orchestrates model predictions with valuation.
"""

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import and_
from app.db.models import Prediction, PredictionModel, Event, OddsSnapshot, Bookmaker
from app.schemas.base import PredictionRead
from app.models.base import BaseSportModel, EventData
from app.utils.probability import DeVigging, calculate_expected_value, ProbabilityCalibrator
from app.utils.kelly import KellyCriterion
from typing import List, Optional, Dict, Tuple
from uuid import UUID
import logging

logger = logging.getLogger(__name__)


class PredictionService:
    """Service for generating and storing predictions."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def generate_prediction(
        self,
        event_id: UUID,
        model: BaseSportModel,
        event_data: EventData,
        min_confidence: float = 0.0,
    ) -> List[PredictionRead]:
        """
        Generate predictions for an event using a model.

        Steps:
        1. Get raw model predictions
        2. Validate probabilities
        3. Calibrate probabilities
        4. Store in database

        Args:
            event_id: Event to predict
            model: Prediction model instance
            event_data: Event data for model input
            min_confidence: Skip predictions below this confidence

        Returns:
            List of stored predictions
        """
        try:
            # Get raw model predictions
            model_outputs = await model.predict(event_data)

            # Filter by confidence
            if min_confidence > 0:
                model_outputs = [
                    mo for mo in model_outputs
                    if (mo.confidence or 0) >= min_confidence
                ]

            # Calibrate probabilities
            raw_probs = {mo.outcome_name: mo.probability for mo in model_outputs}

            if not model.validate_probabilities(raw_probs):
                logger.error(f"Invalid probabilities from model {model.name}: {raw_probs}")
                return []

            calibrated_probs = await model.calibrate_probabilities(raw_probs)

            # Store predictions
            predictions = []

            for mo in model_outputs:
                db_prediction = Prediction(
                    event_id=event_id,
                    model_id=model.model_id,
                    outcome_name=mo.outcome_name,
                    probability=mo.probability,
                    probability_calibrated=calibrated_probs.get(mo.outcome_name, mo.probability),
                    confidence=mo.confidence,
                    reasoning=mo.reasoning or {},
                )
                self.session.add(db_prediction)
                await self.session.flush()
                predictions.append(PredictionRead.model_validate(db_prediction))

            logger.info(f"Generated {len(predictions)} predictions for event {event_id}")
            return predictions

        except Exception as e:
            logger.error(f"Error generating predictions: {e}")
            return []

    async def get_predictions_for_event(self, event_id: UUID) -> List[PredictionRead]:
        """Get all predictions for an event."""
        result = await self.session.execute(
            select(Prediction).where(Prediction.event_id == event_id)
        )
        predictions = result.scalars().all()
        return [PredictionRead.model_validate(p) for p in predictions]

    async def find_ev_opportunities(
        self,
        event_id: UUID,
        min_ev: float = 0.05,
    ) -> List[Dict]:
        """
        Find EV+ opportunities for an event (across bookmakers).

        Steps:
        1. Get predictions for event
        2. Get odds snapshots from all bookmakers
        3. For each prediction+bookmaker combo:
           - De-vig bookmaker odds
           - Calculate EV
           - If EV > min_ev, return as opportunity

        Args:
            event_id: Event to analyze
            min_ev: Minimum EV threshold (0.05 = 5%)

        Returns:
            List of dicts: {
                prediction_id, outcome, model_prob, bookmaker, odds,
                devigged_prob, ev, recommended_stake
            }
        """
        # Get predictions
        predictions_result = await self.session.execute(
            select(Prediction).where(Prediction.event_id == event_id)
        )
        predictions = predictions_result.scalars().all()

        if not predictions:
            return []

        # Get odds snapshots
        odds_result = await self.session.execute(
            select(OddsSnapshot).where(OddsSnapshot.event_id == event_id)
        )
        odds_snapshots = odds_result.scalars().all()

        if not odds_snapshots:
            return []

        # Group odds by bookmaker and outcome
        odds_by_bookmaker_outcome = {}  # {bookmaker_id: {outcome: odds}}

        for snapshot in odds_snapshots:
            if snapshot.bookmaker_id not in odds_by_bookmaker_outcome:
                odds_by_bookmaker_outcome[snapshot.bookmaker_id] = {}

            odds_by_bookmaker_outcome[snapshot.bookmaker_id][snapshot.outcome_name] = (
                snapshot.decimal_odds
            )

        # Find opportunities
        opportunities = []

        for prediction in predictions:
            for bookmaker_id, outcome_odds in odds_by_bookmaker_outcome.items():
                if prediction.outcome_name not in outcome_odds:
                    continue

                odds = outcome_odds[prediction.outcome_name]
                model_prob = prediction.probability_calibrated or prediction.probability

                # De-vig bookmaker odds for all outcomes
                all_outcome_odds = outcome_odds
                implied_probs = DeVigging.implied_from_odds(all_outcome_odds)
                devigged_probs = DeVigging.multiplicative(implied_probs)

                devigged_prob = devigged_probs.get(prediction.outcome_name, 0.0)

                # Calculate EV
                try:
                    ev = calculate_expected_value(model_prob, odds, devigged=True)
                except:
                    continue

                # Only include if EV > threshold
                if ev >= min_ev:
                    # Get bookmaker name
                    bm_result = await self.session.execute(
                        select(Bookmaker).where(Bookmaker.id == bookmaker_id)
                    )
                    bookmaker = bm_result.scalar_one_or_none()

                    opportunities.append({
                        "prediction_id": prediction.id,
                        "outcome": prediction.outcome_name,
                        "model_probability": float(model_prob),
                        "bookmaker": bookmaker.name if bookmaker else f"Bookmaker_{bookmaker_id}",
                        "decimal_odds": float(odds),
                        "devigged_probability": float(devigged_prob),
                        "expected_value": float(ev),
                    })

        # Sort by EV (highest first)
        opportunities.sort(key=lambda x: x["expected_value"], reverse=True)

        return opportunities

    async def commit(self):
        """Commit changes."""
        await self.session.commit()
