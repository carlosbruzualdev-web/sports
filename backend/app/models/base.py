"""
Base model interface for sport prediction (Strategy Pattern).
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from uuid import UUID


@dataclass
class ModelOutput:
    """Output from a prediction model."""
    event_id: UUID
    outcome_name: str
    probability: float  # 0.0 - 1.0
    confidence: Optional[float] = None  # Measure of uncertainty
    reasoning: Dict = None  # Debug info (feature importances, etc.)


@dataclass
class EventData:
    """Input data for model prediction."""
    event_id: UUID
    home_competitor_id: UUID
    away_competitor_id: UUID
    league_id: UUID
    sport_id: int
    scheduled_start: str
    event_metrics: Dict  # Sport-specific metrics (xG, pace, etc.)
    metadata: Dict = None


class BaseSportModel(ABC):
    """
    Abstract base class for sport-specific prediction models.

    All models inherit from this and implement:
    - Training logic
    - Prediction logic
    - Probability calibration
    """

    def __init__(self, model_id: UUID, name: str, sport_id: int, hyperparameters: Dict = None):
        """
        Initialize model.

        Args:
            model_id: Unique identifier for this model instance
            name: Human-readable name
            sport_id: Sport ID this model predicts for
            hyperparameters: Model-specific configuration
        """
        self.model_id = model_id
        self.name = name
        self.sport_id = sport_id
        self.hyperparameters = hyperparameters or {}
        self.is_trained = False

    @abstractmethod
    async def train(self, training_data: List[Dict]) -> None:
        """
        Train the model on historical data.

        Args:
            training_data: List of historical events with outcomes

        Raises:
            NotImplementedError: Subclass must implement
        """
        pass

    @abstractmethod
    async def predict(self, event_data: EventData) -> List[ModelOutput]:
        """
        Generate probability predictions for event outcomes.

        Args:
            event_data: Event to predict

        Returns:
            List of ModelOutput (one per outcome)

        Raises:
            NotImplementedError: Subclass must implement
        """
        pass

    @abstractmethod
    def get_model_type(self) -> str:
        """Return model type identifier (e.g., 'poisson_football')."""
        pass

    async def calibrate_probabilities(
        self,
        raw_probabilities: Dict[str, float]
    ) -> Dict[str, float]:
        """
        Calibrate raw model probabilities.

        Common calibrations:
        - Temperature scaling
        - Isotonic regression
        - Platt scaling

        Default: Identity (no calibration)

        Args:
            raw_probabilities: {outcome_name: probability}

        Returns:
            {outcome_name: calibrated_probability}
        """
        # Default: return as-is
        return raw_probabilities

    def validate_probabilities(self, probabilities: Dict[str, float]) -> bool:
        """
        Validate that probabilities are valid (sum to ~1.0, all in [0, 1]).

        Args:
            probabilities: {outcome_name: probability}

        Returns:
            True if valid, False otherwise
        """
        if not probabilities:
            return False

        # Check all in [0, 1]
        if any(p < 0 or p > 1 for p in probabilities.values()):
            return False

        # Check sum is close to 1.0 (allow small floating point errors)
        total = sum(probabilities.values())
        return abs(total - 1.0) < 0.01

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} id={self.model_id} name={self.name}>"
