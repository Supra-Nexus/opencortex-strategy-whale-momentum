"""
Whale Momentum Strategy Configuration

Example configuration showing how to structure strategy parameters.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class WhaleStrategyConfig:
    """
    Configuration for whale momentum strategy.

    This is an example showing how to structure your strategy configuration.
    Customize these parameters for your own strategy.
    """

    # Strategy metadata
    strategy_name: str = "whale_momentum"
    version: str = "1.0.0"

    # Trading parameters
    enabled: bool = True
    paper_trading: bool = True  # Start in paper trading mode

    # Risk management
    max_position_size_pct: float = 8.0  # Max % of portfolio per position
    stop_loss_pct: float = 2.5  # Stop loss percentage
    take_profit_pct: float = 5.0  # Take profit percentage

    # Timeframes
    analysis_interval_seconds: int = 60  # How often to analyze
    max_hold_time_minutes: int = 180  # Maximum hold time

    # Confidence thresholds
    min_confidence: float = 0.55  # Minimum confidence to trade
    high_confidence: float = 0.75  # High confidence threshold

    # Data sources
    use_market_data: bool = True
    use_social_signals: bool = False  # Optional feature
    use_onchain_data: bool = False  # Optional feature


def get_default_config() -> WhaleStrategyConfig:
    """Get default configuration."""
    return WhaleStrategyConfig()


def validate_config(config: WhaleStrategyConfig) -> bool:
    """
    Validate configuration parameters.

    Returns:
        True if config is valid, False otherwise
    """
    if config.max_position_size_pct <= 0 or config.max_position_size_pct > 100:
        return False

    if config.stop_loss_pct <= 0:
        return False

    if config.min_confidence < 0 or config.min_confidence > 1:
        return False

    return True
