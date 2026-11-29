"""
Kelly Criterion utilities for optimal bet sizing.
"""

import numpy as np
import logging

logger = logging.getLogger(__name__)


class KellyCriterion:
    """Kelly Criterion bet sizing."""

    @staticmethod
    def calculate_kelly_fraction(
        win_probability: float,
        decimal_odds: float,
    ) -> float:
        """
        Calculate Kelly fraction (% of bankroll to wager).

        Kelly Formula: f* = (b*p - q) / b

        Where:
        - f* = fraction of bankroll
        - b = odds - 1 (net return ratio)
        - p = probability of winning
        - q = 1 - p (probability of losing)

        Example:
        - Odds: 2.5, Probability: 0.60
        - b = 2.5 - 1 = 1.5
        - f* = (1.5 * 0.60 - 0.40) / 1.5 = (0.90 - 0.40) / 1.5 = 0.333 (33.3%)

        Args:
            win_probability: Probability model predicts [0, 1]
            decimal_odds: Decimal odds offered

        Returns:
            Kelly fraction [0, 1] where:
            - Positive: recommended bet size
            - Negative or zero: skip the bet (negative EV)
        """
        if not (0 < win_probability < 1):
            raise ValueError(f"Probability must be in (0, 1), got {win_probability}")

        if decimal_odds <= 1:
            raise ValueError(f"Odds must be > 1.0, got {decimal_odds}")

        b = decimal_odds - 1.0
        p = win_probability
        q = 1.0 - p

        kelly_frac = (b * p - q) / b

        return max(0.0, kelly_frac)  # Never negative

    @staticmethod
    def apply_kelly_fraction(
        kelly_full: float,
        kelly_fraction: float = 0.25,
    ) -> float:
        """
        Apply Kelly fraction multiplier for conservative betting.

        Conservative approaches:
        - Full Kelly (1.0): Aggressive, can lead to large swings
        - Half Kelly (0.5): Balanced, commonly used
        - Quarter Kelly (0.25): Very conservative, reduce variance
        - Tenth Kelly (0.1): Ultra-conservative

        Args:
            kelly_full: Full Kelly fraction (from calculate_kelly_fraction)
            kelly_fraction: Multiplier [0, 1] (0.25 = use 25% of full Kelly)

        Returns:
            Adjusted bet fraction
        """
        if not (0 <= kelly_fraction <= 1):
            raise ValueError(f"Kelly fraction must be in [0, 1], got {kelly_fraction}")

        return kelly_full * kelly_fraction

    @staticmethod
    def calculate_stake(
        bankroll: float,
        kelly_full: float,
        kelly_fraction: float = 0.25,
        min_exposure_pct: float = 0.0,
        max_exposure_pct: float = 5.0,
    ) -> float:
        """
        Calculate actual stake (amount to wager).

        Applies Kelly, Kelly fraction, and exposure limits.

        Args:
            bankroll: Total available bankroll
            kelly_full: Full Kelly fraction
            kelly_fraction: Multiplier for Kelly (0.25 = quarter Kelly)
            min_exposure_pct: Minimum exposure (usually 0)
            max_exposure_pct: Maximum exposure as % of bankroll

        Returns:
            Stake amount (in currency units)
        """
        if bankroll <= 0:
            raise ValueError(f"Bankroll must be positive, got {bankroll}")

        # Apply Kelly fraction
        adjusted_kelly = KellyCriterion.apply_kelly_fraction(kelly_full, kelly_fraction)

        # Calculate base stake
        base_stake = bankroll * adjusted_kelly

        # Apply exposure limits
        min_stake = bankroll * (min_exposure_pct / 100.0)
        max_stake = bankroll * (max_exposure_pct / 100.0)

        # Clamp stake within limits
        stake = np.clip(base_stake, min_stake, max_stake)

        return stake

    @staticmethod
    def calculate_max_drawdown(
        cumulative_pnl: np.ndarray,
    ) -> float:
        """
        Calculate maximum drawdown over a series of bets.

        Drawdown = Peak - Trough / Peak (as percentage)

        Args:
            cumulative_pnl: Array of cumulative profit/loss

        Returns:
            Maximum drawdown as fraction [0, 1]
        """
        if len(cumulative_pnl) == 0:
            return 0.0

        cumulative_pnl = np.array(cumulative_pnl, dtype=np.float64)

        # Compute running maximum
        running_max = np.maximum.accumulate(cumulative_pnl)

        # Compute drawdown at each point
        drawdown = (cumulative_pnl - running_max) / (running_max + 1e-10)

        # Return maximum (most negative)
        return float(np.min(drawdown))

    @staticmethod
    def simulate_kelly(
        bets: list,  # List of dicts: {odds, prob, win: True/False}
        initial_bankroll: float,
        kelly_fraction: float = 0.25,
    ) -> dict:
        """
        Simulate a series of bets using Kelly criterion.

        Args:
            bets: List of bets with outcomes
            initial_bankroll: Starting bankroll
            kelly_fraction: Kelly multiplier

        Returns:
            {
                'final_bankroll': float,
                'roi': float,
                'drawdown': float,
                'cumulative_pnl': [float],
                'num_bets': int,
            }
        """
        bankroll = initial_bankroll
        cumulative_pnl = [0.0]

        for bet in bets:
            odds = bet['odds']
            prob = bet['prob']
            won = bet['win']

            # Kelly stake
            kelly_full = KellyCriterion.calculate_kelly_fraction(prob, odds)
            stake = KellyCriterion.apply_kelly_fraction(kelly_full, kelly_fraction)
            stake *= bankroll

            # Outcome
            if won:
                pnl = stake * (odds - 1)
            else:
                pnl = -stake

            bankroll += pnl
            cumulative_pnl.append(cumulative_pnl[-1] + pnl)

        # Calculate metrics
        total_pnl = bankroll - initial_bankroll
        roi = total_pnl / initial_bankroll if initial_bankroll > 0 else 0.0
        drawdown = KellyCriterion.calculate_max_drawdown(cumulative_pnl[1:])

        return {
            'final_bankroll': bankroll,
            'total_pnl': total_pnl,
            'roi': roi,
            'max_drawdown': abs(drawdown),
            'cumulative_pnl': cumulative_pnl[1:],
            'num_bets': len(bets),
        }
