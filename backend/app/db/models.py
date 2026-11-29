"""
SQLAlchemy ORM models for Sports Betting Platform.
All models use async-first design with PostgreSQL 16 JSON support.
"""

from sqlalchemy import (
    Integer,
    String,
    Boolean,
    DateTime,
    ForeignKey,
    JSON,
    Numeric,
    SmallInteger,
    Text,
    Index,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship, Mapped, mapped_column
from sqlalchemy.dialects.postgresql import UUID, JSONB
from datetime import datetime
import uuid


from app.db.database import Base


# ============================================================================
# CORE ENTITIES
# ============================================================================


class Sport(Base):
    """Sport entity (Football, Basketball, etc.)"""

    __tablename__ = "sports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    outcome_format: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # '1X2', 'MONEYLINE', etc.
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    leagues = relationship("League", back_populates="sport", cascade="all, delete-orphan")
    competitors = relationship("Competitor", back_populates="sport", cascade="all, delete-orphan")
    events = relationship("Event", back_populates="sport", cascade="all, delete-orphan")
    models = relationship("PredictionModel", back_populates="sport", cascade="all, delete-orphan")


class League(Base):
    """League entity (Premier League, NBA, etc.)"""

    __tablename__ = "leagues"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sport_id: Mapped[int] = mapped_column(ForeignKey("sports.id", ondelete="CASCADE"), nullable=False)
    code: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    country: Mapped[str | None] = mapped_column(String(100))
    tier_level: Mapped[int] = mapped_column(Integer, default=1)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    metadata: Mapped[dict] = mapped_column(JSONB, default={})
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    sport = relationship("Sport", back_populates="leagues")
    competitors = relationship("Competitor", back_populates="league", cascade="all, delete-orphan")
    events = relationship("Event", back_populates="league", cascade="all, delete-orphan")

    __table_args__ = (Index("idx_leagues_sport_id", "sport_id"),)


class Competitor(Base):
    """Competitor entity (Teams, Players, etc.)"""

    __tablename__ = "competitors"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sport_id: Mapped[int] = mapped_column(ForeignKey("sports.id", ondelete="CASCADE"), nullable=False)
    league_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("leagues.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    country: Mapped[str | None] = mapped_column(String(100))
    external_id: Mapped[str | None] = mapped_column(String(100))
    metadata: Mapped[dict] = mapped_column(JSONB, default={})
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    sport = relationship("Sport", back_populates="competitors")
    league = relationship("League", back_populates="competitors")
    home_events = relationship(
        "Event",
        foreign_keys="Event.home_competitor_id",
        back_populates="home_competitor",
        cascade="all, delete-orphan",
    )
    away_events = relationship(
        "Event",
        foreign_keys="Event.away_competitor_id",
        back_populates="away_competitor",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        Index("idx_competitors_sport_league", "sport_id", "league_id"),
        Index("idx_competitors_name", "name"),
    )


class EntityMapping(Base):
    """Entity mapping for external provider IDs"""

    __tablename__ = "entity_mappings"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    entity_type: Mapped[str] = mapped_column(String(50), nullable=False)
    internal_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    provider_name: Mapped[str] = mapped_column(String(100), nullable=False)
    external_id: Mapped[str] = mapped_column(String(255), nullable=False)
    external_name: Mapped[str | None] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )

    __table_args__ = (
        UniqueConstraint(
            "entity_type", "internal_id", "provider_name", "external_id", name="uq_entity_mapping"
        ),
        Index("idx_entity_mappings_internal", "entity_type", "internal_id"),
        Index("idx_entity_mappings_external", "provider_name", "external_id"),
    )


class Event(Base):
    """Event entity (Match, Game, etc.)"""

    __tablename__ = "events"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    league_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("leagues.id", ondelete="CASCADE"), nullable=False
    )
    sport_id: Mapped[int] = mapped_column(ForeignKey("sports.id", ondelete="CASCADE"), nullable=False)
    home_competitor_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("competitors.id", ondelete="CASCADE"), nullable=False
    )
    away_competitor_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("competitors.id", ondelete="CASCADE"), nullable=False
    )
    scheduled_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_live: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[str] = mapped_column(
        String(50), default="scheduled"
    )  # 'scheduled', 'live', 'completed', 'cancelled', 'postponed'
    final_result: Mapped[dict | None] = mapped_column(JSONB)
    event_metrics: Mapped[dict] = mapped_column(JSONB, default={})
    metadata: Mapped[dict] = mapped_column(JSONB, default={})
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    league = relationship("League", back_populates="events")
    sport = relationship("Sport", back_populates="events")
    home_competitor = relationship("Competitor", foreign_keys=[home_competitor_id], back_populates="home_events")
    away_competitor = relationship("Competitor", foreign_keys=[away_competitor_id], back_populates="away_events")
    odds_snapshots = relationship("OddsSnapshot", back_populates="event", cascade="all, delete-orphan")
    predictions = relationship("Prediction", back_populates="event", cascade="all, delete-orphan")
    backtest_predictions = relationship(
        "BacktestPrediction", back_populates="event", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("idx_events_scheduled_start", "scheduled_start"),
        Index("idx_events_league_sport", "league_id", "sport_id"),
        Index("idx_events_status", "status"),
        Index("idx_events_metrics_jsonb", "event_metrics", postgresql_using="gin"),
    )


# ============================================================================
# ODDS & MARKET DATA
# ============================================================================


class Bookmaker(Base):
    """Bookmaker entity (Bet365, DraftKings, etc.)"""

    __tablename__ = "bookmakers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    country: Mapped[str | None] = mapped_column(String(100))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    odds_snapshots = relationship("OddsSnapshot", back_populates="bookmaker", cascade="all, delete-orphan")
    backtest_predictions = relationship(
        "BacktestPrediction", back_populates="bookmaker", cascade="all, delete-orphan"
    )


class OddsSnapshot(Base):
    """Time-series snapshot of odds for event outcomes"""

    __tablename__ = "odds_snapshots"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    bookmaker_id: Mapped[int] = mapped_column(
        ForeignKey("bookmakers.id", ondelete="CASCADE"), nullable=False
    )
    outcome_name: Mapped[str] = mapped_column(String(50), nullable=False)  # '1', 'X', '2', etc.
    outcome_index: Mapped[int | None] = mapped_column(SmallInteger)
    decimal_odds: Mapped[float] = mapped_column(Numeric(6, 3), nullable=False)
    american_odds: Mapped[int | None] = mapped_column(Integer)
    fractional_odds: Mapped[str | None] = mapped_column(String(20))
    probability_implied: Mapped[float] = mapped_column(Numeric(5, 4))  # Before de-vigging
    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    is_live: Mapped[bool] = mapped_column(Boolean, default=False)

    # Relationships
    event = relationship("Event", back_populates="odds_snapshots")
    bookmaker = relationship("Bookmaker", back_populates="odds_snapshots")

    __table_args__ = (
        Index("idx_odds_snapshots_event_bookmaker", "event_id", "bookmaker_id"),
        Index("idx_odds_snapshots_captured_at", "captured_at"),
        Index("idx_odds_snapshots_is_live", "is_live"),
    )


# ============================================================================
# PREDICTIONS & MODELS
# ============================================================================


class PredictionModel(Base):
    """Prediction model definition"""

    __tablename__ = "prediction_models"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sport_id: Mapped[int] = mapped_column(ForeignKey("sports.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    model_type: Mapped[str] = mapped_column(
        String(100), nullable=False
    )  # 'poisson_football', 'elo_rating', 'tabular_ml', etc.
    version: Mapped[str | None] = mapped_column(String(50))
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    hyperparameters: Mapped[dict] = mapped_column(JSONB, default={})
    metadata: Mapped[dict] = mapped_column(JSONB, default={})
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    sport = relationship("Sport", back_populates="models")
    predictions = relationship("Prediction", back_populates="model", cascade="all, delete-orphan")
    backtest_runs = relationship("BacktestRun", back_populates="model", cascade="all, delete-orphan")


class Prediction(Base):
    """Probabilistic forecast for an event outcome"""

    __tablename__ = "predictions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    event_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    model_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("prediction_models.id", ondelete="CASCADE"), nullable=False
    )
    outcome_name: Mapped[str] = mapped_column(String(50), nullable=False)
    probability: Mapped[float] = mapped_column(Numeric(5, 4), nullable=False)
    probability_calibrated: Mapped[float | None] = mapped_column(Numeric(5, 4))
    confidence: Mapped[float | None] = mapped_column(Numeric(5, 4))
    reasoning: Mapped[dict] = mapped_column(JSONB, default={})
    predicted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    event = relationship("Event", back_populates="predictions")
    model = relationship("PredictionModel", back_populates="predictions")

    __table_args__ = (
        Index("idx_predictions_event_model", "event_id", "model_id"),
        Index("idx_predictions_predicted_at", "predicted_at"),
    )


# ============================================================================
# BACKTESTING
# ============================================================================


class BacktestRun(Base):
    """Backtest simulation session"""

    __tablename__ = "backtest_runs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    model_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("prediction_models.id", ondelete="CASCADE"), nullable=False
    )
    start_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    initial_bankroll: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    final_bankroll: Mapped[float | None] = mapped_column(Numeric(12, 2))
    total_profit_loss: Mapped[float | None] = mapped_column(Numeric(12, 2))
    roi: Mapped[float | None] = mapped_column(Numeric(7, 4))
    win_rate: Mapped[float | None] = mapped_column(Numeric(5, 4))
    total_predictions: Mapped[int | None] = mapped_column(Integer)
    winning_predictions: Mapped[int | None] = mapped_column(Integer)
    losing_predictions: Mapped[int | None] = mapped_column(Integer)
    max_drawdown: Mapped[float | None] = mapped_column(Numeric(7, 4))
    max_win: Mapped[float | None] = mapped_column(Numeric(12, 2))
    max_loss: Mapped[float | None] = mapped_column(Numeric(12, 2))
    avg_odds: Mapped[float | None] = mapped_column(Numeric(6, 3))
    kelly_fraction: Mapped[float | None] = mapped_column(Numeric(3, 2))
    devig_method: Mapped[str | None] = mapped_column(String(50))
    min_confidence: Mapped[float | None] = mapped_column(Numeric(5, 4))
    max_exposure_pct: Mapped[float | None] = mapped_column(Numeric(5, 2))
    brier_score: Mapped[float | None] = mapped_column(Numeric(5, 4))
    log_loss: Mapped[float | None] = mapped_column(Numeric(10, 6))
    status: Mapped[str] = mapped_column(
        String(50), default="pending"
    )  # 'pending', 'running', 'completed', 'failed'
    error_message: Mapped[str | None] = mapped_column(Text)
    metadata: Mapped[dict] = mapped_column(JSONB, default={})
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Relationships
    model = relationship("PredictionModel", back_populates="backtest_runs")
    predictions = relationship("BacktestPrediction", back_populates="backtest_run", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_backtest_runs_model_dates", "model_id", "start_date", "end_date"),
        Index("idx_backtest_runs_status", "status"),
    )


class BacktestPrediction(Base):
    """Detailed prediction record in a backtest"""

    __tablename__ = "backtest_predictions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    backtest_run_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("backtest_runs.id", ondelete="CASCADE"), nullable=False
    )
    event_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("events.id", ondelete="CASCADE"), nullable=False
    )
    prediction_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("predictions.id", ondelete="SET NULL")
    )
    outcome_name: Mapped[str] = mapped_column(String(50), nullable=False)
    model_probability: Mapped[float] = mapped_column(Numeric(5, 4), nullable=False)
    calibrated_probability: Mapped[float | None] = mapped_column(Numeric(5, 4))
    bookmaker_id: Mapped[int | None] = mapped_column(ForeignKey("bookmakers.id", ondelete="SET NULL"))
    decimal_odds: Mapped[float | None] = mapped_column(Numeric(6, 3))
    devigged_probability: Mapped[float | None] = mapped_column(Numeric(5, 4))
    expected_value: Mapped[float | None] = mapped_column(Numeric(7, 4))
    stake: Mapped[float | None] = mapped_column(Numeric(10, 2))
    actual_outcome: Mapped[str | None] = mapped_column(String(50))
    profit_loss: Mapped[float | None] = mapped_column(Numeric(10, 2))
    closing_line_value: Mapped[float | None] = mapped_column(Numeric(7, 4))
    brier_score_component: Mapped[float | None] = mapped_column(Numeric(5, 4))
    log_loss_component: Mapped[float | None] = mapped_column(Numeric(10, 6))
    is_won: Mapped[bool | None] = mapped_column(Boolean)
    metadata: Mapped[dict] = mapped_column(JSONB, default={})
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    # Relationships
    backtest_run = relationship("BacktestRun", back_populates="predictions")
    event = relationship("Event", back_populates="backtest_predictions")
    bookmaker = relationship("Bookmaker", back_populates="backtest_predictions")

    __table_args__ = (
        Index("idx_backtest_predictions_backtest_event", "backtest_run_id", "event_id"),
        Index("idx_backtest_predictions_outcome", "backtest_run_id", "outcome_name"),
    )
