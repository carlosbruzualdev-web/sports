"""
Probability utilities: de-vigging, calibration, etc.
"""

from typing import Dict
import numpy as np
import logging

logger = logging.getLogger(__name__)


class ProbabilityCalibrator:
    """Probability calibration utilities."""

    @staticmethod
    def apply_temperature_scaling(probabilities: Dict[str, float], temperature: float = 1.0) -> Dict[str, float]:
        """
        Apply temperature scaling to probabilities.

        Temperature > 1.0 → flattens (less confident)
        Temperature < 1.0 → sharpens (more confident)

        Formula: p_scaled = exp(log(p) / T) / sum(exp(log(p_i) / T))

        Args:
            probabilities: {outcome: probability}
            temperature: Scaling factor (default 1.0 = no change)

        Returns:
            Calibrated probabilities
        """
        if temperature <= 0:
            raise ValueError("Temperature must be positive")

        if temperature == 1.0:
            return probabilities.copy()

        probs = np.array(list(probabilities.values()), dtype=np.float64)

        # Avoid log(0)
        probs = np.clip(probs, 1e-15, 1 - 1e-15)

        # Apply temperature
        scaled = np.exp(np.log(probs) / temperature)
        scaled = scaled / np.sum(scaled)  # Normalize

        return dict(zip(probabilities.keys(), scaled.tolist()))

    @staticmethod
    def platt_scaling(logits: np.ndarray, a: float, b: float) -> np.ndarray:
        """
        Platt scaling for binary classification.

        p_scaled = 1 / (1 + exp(a * log_odds + b))

        Args:
            logits: Log-odds or decision values
            a: Slope parameter
            b: Intercept parameter

        Returns:
            Calibrated probabilities [0, 1]
        """
        return 1.0 / (1.0 + np.exp(a * logits + b))


class DeVigging:
    """
    Remove bookmaker margin (vigorish) from implied probabilities.

    The sum of implied probabilities across all outcomes exceeds 1.0 due to
    the bookmaker's margin. De-vigging recovers "true" probabilities.
    """

    @staticmethod
    def multiplicative(implied_probs: Dict[str, float]) -> Dict[str, float]:
        """
        Multiplicative de-vigging method (most common).

        Each probability is scaled by factor = 1 / sum(implied_probs)

        Formula:
            p_true = p_implied * (1 / sum(p_implied))

        Args:
            implied_probs: {outcome: implied_probability}

        Returns:
            {outcome: devigged_probability}
        """
        total = sum(implied_probs.values())

        if total <= 0:
            logger.warning("Invalid implied probabilities sum: %s", total)
            return implied_probs.copy()

        factor = 1.0 / total
        return {outcome: prob * factor for outcome, prob in implied_probs.items()}

    @staticmethod
    def shin(implied_probs: Dict[str, float]) -> Dict[str, float]:
        """
        Shin's de-vigging method (more complex, accounts for edge cases).

        Better for markets with extreme odds or unbalanced probabilities.

        Based on:
        Shin, H. S. (1992). "Prices of State Contingent Claims with
        Insider Information, and the Speculative Behavior of Agentsʼ"

        Args:
            implied_probs: {outcome: implied_probability}

        Returns:
            {outcome: devigged_probability}
        """
        probs = np.array(list(implied_probs.values()), dtype=np.float64)
        n = len(probs)

        if n == 0 or np.any(probs <= 0):
            logger.warning("Invalid probabilities for Shin de-vigging")
            return implied_probs.copy()

        # Avoid division by zero
        probs = np.clip(probs, 1e-10, 1 - 1e-10)

        # Shin's formula (iterative approach)
        # z = sqrt(sum(1/p_i)^2 - n) / (n - 1)
        inv_probs = 1.0 / probs
        numerator = np.sqrt(np.sum(inv_probs) ** 2 - n)
        z = numerator / (n - 1)

        # True probabilities
        true_probs = z / (inv_probs * (z + 1))
        true_probs = true_probs / np.sum(true_probs)  # Normalize

        return dict(zip(implied_probs.keys(), true_probs.tolist()))

    @staticmethod
    def implied_from_odds(odds: Dict[str, float]) -> Dict[str, float]:
        """
        Convert decimal odds to implied probabilities.

        Formula: p_implied = 1 / decimal_odds

        Args:
            odds: {outcome: decimal_odds}

        Returns:
            {outcome: implied_probability}
        """
        return {outcome: 1.0 / odd for outcome, odd in odds.items()}

    @staticmethod
    def odds_from_probability(probs: Dict[str, float]) -> Dict[str, float]:
        """
        Convert probabilities to decimal odds.

        Formula: odds = 1 / probability

        Args:
            probs: {outcome: probability}

        Returns:
            {outcome: decimal_odds}
        """
        return {outcome: 1.0 / prob for outcome, prob in probs.items() if prob > 0}


def calculate_expected_value(
    model_probability: float,
    decimal_odds: float,
    devigged: bool = True,
) -> float:
    """
    Calculate expected value of a bet.

    EV = (P_model * Odds) - 1

    Positive EV → bet has positive expected value
    Negative EV → skip bet

    Args:
        model_probability: Model's estimated probability [0, 1]
        decimal_odds: Bookmaker decimal odds
        devigged: Whether probability has been de-vigged

    Returns:
        Expected value as a decimal
    """
    if model_probability <= 0 or model_probability > 1:
        raise ValueError(f"Invalid probability: {model_probability}")

    if decimal_odds <= 1:
        raise ValueError(f"Odds must be > 1.0, got {decimal_odds}")

    ev = (model_probability * decimal_odds) - 1.0
    return ev


def calculate_roi(total_profit_loss: float, total_staked: float) -> float:
    """
    Calculate Return on Investment.

    ROI = Profit / Staked

    Args:
        total_profit_loss: Total P&L
        total_staked: Total amount wagered

    Returns:
        ROI as decimal (0.15 = 15%)
    """
    if total_staked == 0:
        return 0.0
    return total_profit_loss / total_staked


def calculate_win_rate(wins: int, total: int) -> float:
    """Calculate win rate (percentage of winning predictions)."""
    if total == 0:
        return 0.0
    return wins / total


def calculate_brier_score(predicted_probs: np.ndarray, actual_outcomes: np.ndarray) -> float:
    """
    Calculate Brier Score (mean squared error of probabilities).

    BS = (1/N) * sum((p_i - y_i)^2)

    Lower is better. Perfect score = 0.0, worst = 1.0 (or 0.25 for binary).

    Args:
        predicted_probs: Array of predicted probabilities
        actual_outcomes: Array of actual outcomes (0 or 1)

    Returns:
        Brier Score
    """
    return np.mean((predicted_probs - actual_outcomes) ** 2)


def calculate_log_loss(predicted_probs: np.ndarray, actual_outcomes: np.ndarray) -> float:
    """
    Calculate Log-Loss (cross-entropy).

    LL = -(1/N) * sum(y_i * log(p_i) + (1-y_i) * log(1-p_i))

    Lower is better. Perfect score = 0.0.

    Args:
        predicted_probs: Array of predicted probabilities [0, 1]
        actual_outcomes: Array of actual outcomes (0 or 1)

    Returns:
        Log-Loss
    """
    # Avoid log(0) and log(1)
    epsilon = 1e-15
    preds = np.clip(predicted_probs, epsilon, 1 - epsilon)

    return -np.mean(
        actual_outcomes * np.log(preds) + (1 - actual_outcomes) * np.log(1 - preds)
    )


def calculate_closing_line_value(
    model_odds: float,
    actual_closing_odds: float,
) -> float:
    """
    Calculate Closing Line Value (CLV).

    CLV = (Actual_Closing_Odds / Model_Odds) - 1

    Positive CLV → model correctly identified value
    Negative CLV → odds moved against the model

    Use average CLV across all predictions to judge model quality.

    Args:
        model_odds: Odds at time of model prediction
        actual_closing_odds: Odds at market close (just before event)

    Returns:
        CLV as decimal
    """
    if model_odds <= 0:
        return 0.0
    return (actual_closing_odds / model_odds) - 1.0
