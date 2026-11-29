"""
LightGBM tabular machine learning model for multi-outcome predictions.

Flexible model that can handle any sport and outcome type.
"""

from app.models.base import BaseSportModel, ModelOutput, EventData
from typing import Dict, List, Optional
from uuid import UUID
import numpy as np
import pandas as pd
import logging

logger = logging.getLogger(__name__)

try:
    import lightgbm as lgb
    HAS_LIGHTGBM = True
except ImportError:
    HAS_LIGHTGBM = False
    logger.warning("LightGBM not installed, ML model will not work")


class TabularMLModel(BaseSportModel):
    """
    LightGBM-based tabular machine learning model.

    Features from event_metrics (xG, pace, rebounds, etc.)
    Automatically handles multi-class classification.
    """

    def __init__(
        self,
        model_id: UUID,
        name: str,
        sport_id: int,
        hyperparameters: Optional[Dict] = None,
    ):
        """Initialize ML model."""
        if not HAS_LIGHTGBM:
            raise ImportError("LightGBM is required for TabularMLModel")

        super().__init__(model_id, name, sport_id, hyperparameters)

        # LightGBM params
        self.lgb_params = {
            "objective": "multiclass",
            "num_class": 3,  # Will be overridden based on outcomes
            "metric": "multi_logloss",
            "num_leaves": 31,
            "learning_rate": 0.05,
            "verbose": -1,
        }

        if hyperparameters:
            self.lgb_params.update(hyperparameters)

        self.model = None
        self.feature_names = []
        self.outcome_map = {}  # {outcome_name: index}
        self.inverse_outcome_map = {}  # {index: outcome_name}

    async def train(self, training_data: List[Dict]) -> None:
        """
        Train LightGBM model on historical data.

        Expected format per match:
        {
            'home_id': UUID,
            'away_id': UUID,
            'features': {  # Dict of numeric features
                'home_xg': 1.5,
                'away_xg': 0.8,
                'home_possession': 55,
                ...
            },
            'outcome': str,  # '1', 'X', '2', etc.
        }

        Args:
            training_data: Historical matches with outcomes and features
        """
        if not training_data or not HAS_LIGHTGBM:
            logger.warning("Cannot train without data or LightGBM")
            return

        # Extract outcomes
        outcomes = set()
        for match in training_data:
            outcomes.add(match['outcome'])

        outcomes = sorted(outcomes)
        self.outcome_map = {outcome: idx for idx, outcome in enumerate(outcomes)}
        self.inverse_outcome_map = {idx: outcome for outcome, idx in self.outcome_map.items()}

        # Update LightGBM params for actual number of classes
        self.lgb_params["num_class"] = len(outcomes)

        # Build feature matrix
        features_list = []
        targets = []

        for match in training_data:
            features_list.append(match['features'])
            targets.append(self.outcome_map[match['outcome']])

        # Convert to DataFrame for feature consistency
        df_features = pd.DataFrame(features_list)

        self.feature_names = df_features.columns.tolist()

        # Create LightGBM dataset
        train_data = lgb.Dataset(
            df_features,
            label=targets,
            feature_name=self.feature_names,
        )

        # Train
        self.model = lgb.train(
            self.lgb_params,
            train_data,
            num_boost_round=100,
        )

        self.is_trained = True
        logger.info(f"Model {self.name} trained on {len(training_data)} matches")

    async def predict(self, event_data: EventData) -> List[ModelOutput]:
        """
        Predict using LightGBM model.

        Args:
            event_data: Event to predict (must have event_metrics with features)

        Returns:
            List of ModelOutput (one per outcome)
        """
        if not self.is_trained or not self.model:
            # Return uniform probabilities
            n_outcomes = len(self.outcome_map) or 3
            prob = 1.0 / n_outcomes
            return [
                ModelOutput(event_data.event_id, f"outcome_{i}", prob, confidence=0.0)
                for i in range(n_outcomes)
            ]

        # Build feature vector
        features_dict = event_data.event_metrics.copy()

        # Ensure all expected features exist
        for fname in self.feature_names:
            if fname not in features_dict:
                features_dict[fname] = 0.0

        # Order features
        features_array = np.array(
            [features_dict.get(fname, 0.0) for fname in self.feature_names]
        ).reshape(1, -1)

        # Predict
        raw_predictions = self.model.predict(features_array)[0]

        # Convert to probabilities (already summed to 1 by LightGBM)
        probabilities = raw_predictions / np.sum(raw_predictions)

        # Confidence
        probs_sorted = sorted(probabilities, reverse=True)
        confidence = probs_sorted[0] - probs_sorted[1]

        # Create outputs
        outputs = []
        feature_importances = self._get_feature_importances()

        for outcome_idx, prob in enumerate(probabilities):
            outcome_name = self.inverse_outcome_map.get(outcome_idx, f"outcome_{outcome_idx}")

            outputs.append(
                ModelOutput(
                    event_data.event_id,
                    outcome_name,
                    float(prob),
                    confidence=float(confidence),
                    reasoning={
                        "model_type": "LightGBM",
                        "top_features": feature_importances[:5],
                    }
                )
            )

        return outputs

    def _get_feature_importances(self, num_features: int = 5) -> List[Dict]:
        """Get top N feature importances."""
        if not self.model:
            return []

        importances = self.model.feature_importance()
        indices = np.argsort(importances)[::-1][:num_features]

        return [
            {
                "feature": self.feature_names[i],
                "importance": float(importances[i])
            }
            for i in indices if i < len(self.feature_names)
        ]

    def get_model_type(self) -> str:
        """Return model type."""
        return "tabular_ml"
