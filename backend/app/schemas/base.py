"""
Pydantic v2 schemas for request/response validation.
"""

from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime
from uuid import UUID
from typing import Optional


# ============================================================================
# BASE MODELS
# ============================================================================


class SportBase(BaseModel):
    code: str = Field(..., min_length=1, max_length=50)
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    outcome_format: str = Field(..., min_length=1, max_length=50)
    is_active: bool = True


class SportRead(SportBase):
    id: int


class LeagueBase(BaseModel):
    sport_id: int
    code: str = Field(..., min_length=1, max_length=100)
    name: str = Field(..., min_length=1, max_length=255)
    country: Optional[str] = None
    tier_level: int = 1
    is_active: bool = True
    metadata: dict = Field(default_factory=dict)


class LeagueRead(LeagueBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CompetitorBase(BaseModel):
    sport_id: int
    league_id: UUID
    name: str = Field(..., min_length=1, max_length=255)
    country: Optional[str] = None
    external_id: Optional[str] = None
    metadata: dict = Field(default_factory=dict)
    is_active: bool = True


class CompetitorRead(CompetitorBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class EntityMappingBase(BaseModel):
    entity_type: str = Field(..., min_length=1, max_length=50)
    internal_id: UUID
    provider_name: str = Field(..., min_length=1, max_length=100)
    external_id: str = Field(..., min_length=1, max_length=255)
    external_name: Optional[str] = None
    is_active: bool = True


class EntityMappingRead(EntityMappingBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class EventBase(BaseModel):
    league_id: UUID
    sport_id: int
    home_competitor_id: UUID
    away_competitor_id: UUID
    scheduled_start: datetime
    is_live: bool = False
    status: str = "scheduled"
    final_result: Optional[dict] = None
    event_metrics: dict = Field(default_factory=dict)
    metadata: dict = Field(default_factory=dict)


class EventRead(EventBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ============================================================================
# ODDS & MARKET DATA
# ============================================================================


class BookmakerBase(BaseModel):
    code: str = Field(..., min_length=1, max_length=50)
    name: str = Field(..., min_length=1, max_length=255)
    country: Optional[str] = None
    is_active: bool = True


class BookmakerRead(BookmakerBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class OddsSnapshotBase(BaseModel):
    event_id: UUID
    bookmaker_id: int
    outcome_name: str = Field(..., min_length=1, max_length=50)
    outcome_index: Optional[int] = None
    decimal_odds: float = Field(..., gt=0)
    american_odds: Optional[int] = None
    fractional_odds: Optional[str] = None
    probability_implied: Optional[float] = Field(None, ge=0, le=1)
    is_live: bool = False


class OddsSnapshotRead(OddsSnapshotBase):
    id: UUID
    captured_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ============================================================================
# PREDICTIONS & MODELS
# ============================================================================


class PredictionModelBase(BaseModel):
    sport_id: int
    name: str = Field(..., min_length=1, max_length=255)
    model_type: str = Field(..., min_length=1, max_length=100)
    version: Optional[str] = None
    is_active: bool = True
    hyperparameters: dict = Field(default_factory=dict)
    metadata: dict = Field(default_factory=dict)


class PredictionModelRead(PredictionModelBase):
    id: UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PredictionBase(BaseModel):
    event_id: UUID
    model_id: UUID
    outcome_name: str = Field(..., min_length=1, max_length=50)
    probability: float = Field(..., ge=0, le=1)
    probability_calibrated: Optional[float] = Field(None, ge=0, le=1)
    confidence: Optional[float] = Field(None, ge=0, le=1)
    reasoning: dict = Field(default_factory=dict)


class PredictionRead(PredictionBase):
    id: UUID
    predicted_at: datetime
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ============================================================================
# BACKTESTING
# ============================================================================


class BacktestRunBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    model_id: UUID
    start_date: datetime
    end_date: datetime
    initial_bankroll: float = Field(..., gt=0)
    kelly_fraction: Optional[float] = Field(None, ge=0, le=1)
    devig_method: Optional[str] = None
    min_confidence: Optional[float] = Field(None, ge=0, le=1)
    max_exposure_pct: Optional[float] = Field(None, ge=0, le=100)
    metadata: dict = Field(default_factory=dict)


class BacktestRunRead(BacktestRunBase):
    id: UUID
    final_bankroll: Optional[float]
    total_profit_loss: Optional[float]
    roi: Optional[float]
    win_rate: Optional[float]
    total_predictions: Optional[int]
    winning_predictions: Optional[int]
    losing_predictions: Optional[int]
    max_drawdown: Optional[float]
    max_win: Optional[float]
    max_loss: Optional[float]
    avg_odds: Optional[float]
    brier_score: Optional[float]
    log_loss: Optional[float]
    status: str
    error_message: Optional[str]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class BacktestRunCreate(BacktestRunBase):
    pass


class BacktestPredictionBase(BaseModel):
    backtest_run_id: UUID
    event_id: UUID
    prediction_id: Optional[UUID] = None
    outcome_name: str = Field(..., min_length=1, max_length=50)
    model_probability: float = Field(..., ge=0, le=1)
    calibrated_probability: Optional[float] = Field(None, ge=0, le=1)
    bookmaker_id: Optional[int] = None
    decimal_odds: Optional[float] = Field(None, gt=0)
    devigged_probability: Optional[float] = Field(None, ge=0, le=1)
    expected_value: Optional[float] = None
    stake: Optional[float] = None
    actual_outcome: Optional[str] = None
    profit_loss: Optional[float] = None
    closing_line_value: Optional[float] = None
    brier_score_component: Optional[float] = None
    log_loss_component: Optional[float] = None
    is_won: Optional[bool] = None
    metadata: dict = Field(default_factory=dict)


class BacktestPredictionRead(BacktestPredictionBase):
    id: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ============================================================================
# PAGINATION
# ============================================================================


class PaginationParams(BaseModel):
    page: int = Field(1, ge=1)
    page_size: int = Field(50, ge=1, le=500)
    skip: int = Field(0, ge=0)

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size or self.skip


class PaginatedResponse(BaseModel, generic=True):
    total: int
    page: int
    page_size: int
    items: list
