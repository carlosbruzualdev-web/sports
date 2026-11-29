"""
Poisson regression model for low-scoring sports (football/soccer).

Assumes goals follow Poisson distribution with rate λ dependent on team strength.
"""

from app.models.base import BaseSportModel, ModelOutput, EventData
from typing import Dict, List, Optional
from uuid import UUID
import numpy as np
from scipy.stats import poisson
import logging

logger = logging.getLogger(__name__)


class PoissonFootballModel(BaseSportModel):
    """
    Poisson model for football (soccer).

    Methodology:
    1. Estimate attack strength (λ) for each team
    2. Adjust for home advantage
    3. Use Poisson distribution to model goal probabilities
    4. Compute outcome probabilities (1, X, 2)
    """

    def __init__(
        self,
        model_id: UUID,
        name: str,
        sport_id: int,
        hyperparameters: Optional[Dict] = None,
    ):
        """Initialize Poisson model."""
        super().__init__(model_id, name, sport_id, hyperparameters)

        # Default hyperparameters
        self.home_advantage = hyperparameters.get("home_advantage", 0.4) if hyperparameters else 0.4
        self.max_goals = hyperparameters.get("max_goals", 10) if hyperparameters else 10

        # Attack/defense strengths (to be learned from training)
        self.team_attack = {}  # {team_id: attack_strength}
        self.team_defense = {}  # {team_id: defense_strength}
        self.avg_goals_per_match = 2.65  # Historical average

    async def train(self, training_data: List[Dict]) -> None:
        """
        Train model on historical match data.

        Expected format per match:
        {
            'home_id': UUID,
            'away_id': UUID,
            'home_goals': int,
            'away_goals': int,
        }

        Args:
            training_data: Historical matches with outcomes
        """
        if not training_data:
            logger.warning("No training data provided")
            return

        # Initialize team strengths
        team_ids = set()
        for match in training_data:
            team_ids.add(match['home_id'])
            team_ids.add(match['away_id'])

        for team_id in team_ids:
            self.team_attack[team_id] = 1.0
            self.team_defense[team_id] = 1.0

        # Simple iterative update (Expectation-Maximization-like)
        for iteration in range(5):  # 5 iterations
            for team_id in team_ids:
                home_goals = []
                away_goals = []

                for match in training_data:
                    if match['home_id'] == team_id:
                        home_goals.append(match['home_goals'])
                    if match['away_id'] == team_id:
                        away_goals.append(match['away_goals'])

                # Update attack strength (avg goals scored)
                if home_goals or away_goals:
                    all_goals = home_goals + away_goals
                    self.team_attack[team_id] = np.mean(all_goals) if all_goals else 1.0

                # Update defense strength (avg goals conceded)
                away_conceded = []
                home_conceded = []

                for match in training_data:
                    if match['home_id'] == team_id:
                        home_conceded.append(match['away_goals'])
                    if match['away_id'] == team_id:
                        away_conceded.append(match['home_goals'])

                if home_conceded or away_conceded:
                    all_conceded = home_conceded + away_conceded
                    self.team_defense[team_id] = np.mean(all_conceded) if all_conceded else 1.0

        self.is_trained = True
        logger.info(f"Model {self.name} trained on {len(training_data)} matches")

    async def predict(self, event_data: EventData) -> List[ModelOutput]:
        """
        Predict match outcome probabilities using Poisson model.

        Args:
            event_data: Event to predict

        Returns:
            List of ModelOutput (one per outcome: 1, X, 2)
        """
        if not self.is_trained:
            # Return uniform if not trained
            return [
                ModelOutput(event_data.event_id, "1", 1/3, confidence=0.0),
                ModelOutput(event_data.event_id, "X", 1/3, confidence=0.0),
                ModelOutput(event_data.event_id, "2", 1/3, confidence=0.0),
            ]

        home_id = event_data.home_competitor_id
        away_id = event_data.away_competitor_id

        # Get team strengths (default to 1.0 if unknown)
        home_attack = self.team_attack.get(home_id, 1.0)
        home_defense = self.team_defense.get(home_id, 1.0)
        away_attack = self.team_attack.get(away_id, 1.0)
        away_defense = self.team_defense.get(away_id, 1.0)

        # Expected goals (λ for Poisson)
        home_lambda = home_attack / (away_defense + 0.1) * self.avg_goals_per_match * (1 + self.home_advantage)
        away_lambda = away_attack / (home_defense + 0.1) * self.avg_goals_per_match

        # Clamp lambdas
        home_lambda = np.clip(home_lambda, 0.1, 5.0)
        away_lambda = np.clip(away_lambda, 0.1, 5.0)

        # Compute outcome probabilities
        prob_1 = 0.0  # Home win
        prob_x = 0.0  # Draw
        prob_2 = 0.0  # Away win

        for home_goals in range(self.max_goals):
            for away_goals in range(self.max_goals):
                # Poisson probability for this score
                p_home = poisson.pmf(home_goals, home_lambda)
                p_away = poisson.pmf(away_goals, away_lambda)
                p_score = p_home * p_away

                if home_goals > away_goals:
                    prob_1 += p_score
                elif home_goals == away_goals:
                    prob_x += p_score
                else:
                    prob_2 += p_score

        # Normalize
        total = prob_1 + prob_x + prob_2
        if total > 0:
            prob_1 /= total
            prob_x /= total
            prob_2 /= total

        # Confidence based on gap between top 2 outcomes
        probs_sorted = sorted([prob_1, prob_x, prob_2], reverse=True)
        confidence = probs_sorted[0] - probs_sorted[1]

        return [
            ModelOutput(
                event_data.event_id,
                "1",
                prob_1,
                confidence=confidence,
                reasoning={
                    "home_lambda": float(home_lambda),
                    "away_lambda": float(away_lambda),
                    "home_attack": float(home_attack),
                    "away_defense": float(away_defense),
                }
            ),
            ModelOutput(
                event_data.event_id,
                "X",
                prob_x,
                confidence=confidence,
                reasoning={
                    "home_lambda": float(home_lambda),
                    "away_lambda": float(away_lambda),
                }
            ),
            ModelOutput(
                event_data.event_id,
                "2",
                prob_2,
                confidence=confidence,
                reasoning={
                    "away_attack": float(away_attack),
                    "home_defense": float(home_defense),
                }
            ),
        ]

    def get_model_type(self) -> str:
        """Return model type."""
        return "poisson_football"
