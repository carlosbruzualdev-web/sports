"""
Elo rating model for 2-way markets (basketball, tennis, etc.).

Teams have ratings that change based on match outcomes.
Probability calculated from rating difference.
"""

from app.models.base import BaseSportModel, ModelOutput, EventData
from typing import Dict, List, Optional
from uuid import UUID
import numpy as np
import logging

logger = logging.getLogger(__name__)


class EloRatingModel(BaseSportModel):
    """
    Elo rating model for 2-way (moneyline) sports.

    Methodology:
    1. Assign initial ratings to teams
    2. Use rating difference to predict win probability
    3. Update ratings after each match (K-factor adjustment)
    """

    def __init__(
        self,
        model_id: UUID,
        name: str,
        sport_id: int,
        hyperparameters: Optional[Dict] = None,
    ):
        """Initialize Elo model."""
        super().__init__(model_id, name, sport_id, hyperparameters)

        # Hyperparameters
        self.k_factor = hyperparameters.get("k_factor", 32) if hyperparameters else 32
        self.initial_rating = hyperparameters.get("initial_rating", 1500) if hyperparameters else 1500
        self.home_advantage_rating = hyperparameters.get("home_advantage_rating", 50) if hyperparameters else 50

        # Team ratings
        self.ratings = {}  # {team_id: rating}

    async def train(self, training_data: List[Dict]) -> None:
        """
        Train model on historical match data.

        Expected format per match:
        {
            'home_id': UUID,
            'away_id': UUID,
            'home_won': bool,  # True if home team won
        }

        Args:
            training_data: Historical matches with outcomes
        """
        if not training_data:
            logger.warning("No training data provided")
            return

        # Initialize all teams
        for match in training_data:
            if match['home_id'] not in self.ratings:
                self.ratings[match['home_id']] = self.initial_rating
            if match['away_id'] not in self.ratings:
                self.ratings[match['away_id']] = self.initial_rating

        # Update ratings based on historical results
        for match in training_data:
            home_id = match['home_id']
            away_id = match['away_id']
            home_won = match['home_won']

            # Current ratings
            home_rating = self.ratings[home_id] + self.home_advantage_rating
            away_rating = self.ratings[away_id]

            # Expected win probability
            exp_home = self._expected_score(home_rating, away_rating)

            # Actual result (1 if home won, 0 if away won)
            actual_home = 1.0 if home_won else 0.0

            # Update ratings
            self.ratings[home_id] = self.ratings[home_id] + self.k_factor * (actual_home - exp_home)
            self.ratings[away_id] = self.ratings[away_id] + self.k_factor * ((1 - actual_home) - (1 - exp_home))

        self.is_trained = True
        logger.info(f"Model {self.name} trained on {len(training_data)} matches")

    async def predict(self, event_data: EventData) -> List[ModelOutput]:
        """
        Predict match outcome (moneyline) using Elo ratings.

        Args:
            event_data: Event to predict

        Returns:
            List of ModelOutput (one for each outcome: Home/Away)
        """
        home_id = event_data.home_competitor_id
        away_id = event_data.away_competitor_id

        # Get current ratings (initialize if unknown)
        home_rating = self.ratings.get(home_id, self.initial_rating)
        away_rating = self.ratings.get(away_id, self.initial_rating)

        # Apply home advantage
        home_rating_adjusted = home_rating + self.home_advantage_rating

        # Win probability for home team
        prob_home = self._expected_score(home_rating_adjusted, away_rating)
        prob_away = 1.0 - prob_home

        # Confidence based on rating difference
        rating_diff = abs(home_rating - away_rating)
        confidence = abs(prob_home - prob_away)

        return [
            ModelOutput(
                event_data.event_id,
                "H",  # Home
                prob_home,
                confidence=confidence,
                reasoning={
                    "home_rating": float(home_rating),
                    "away_rating": float(away_rating),
                    "rating_diff": float(rating_diff),
                }
            ),
            ModelOutput(
                event_data.event_id,
                "A",  # Away
                prob_away,
                confidence=confidence,
                reasoning={
                    "home_rating": float(home_rating),
                    "away_rating": float(away_rating),
                    "rating_diff": float(rating_diff),
                }
            ),
        ]

    def _expected_score(self, rating1: float, rating2: float) -> float:
        """
        Calculate expected win probability from rating difference.

        Formula: E = 1 / (1 + 10^(-(R1 - R2)/400))

        Args:
            rating1: Team 1 rating
            rating2: Team 2 rating

        Returns:
            Expected probability that team 1 wins [0, 1]
        """
        return 1.0 / (1.0 + 10 ** (-(rating1 - rating2) / 400.0))

    def get_model_type(self) -> str:
        """Return model type."""
        return "elo_rating"

    def get_team_rating(self, team_id: UUID) -> float:
        """Get current rating for a team."""
        return self.ratings.get(team_id, self.initial_rating)
