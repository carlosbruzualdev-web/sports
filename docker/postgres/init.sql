-- ============================================================================
-- SPORTS BETTING PLATFORM - PostgreSQL 16 SCHEMA INITIALIZATION
-- ============================================================================
-- This file is executed once during PostgreSQL container startup.
-- It creates all necessary extensions and indexes for optimal query performance.

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "btree_gist";
CREATE EXTENSION IF NOT EXISTS "btree_gin";

-- Create schemas
CREATE SCHEMA IF NOT EXISTS public;

-- ============================================================================
-- CORE ENTITIES - SPORT-AGNOSTIC STRUCTURE
-- ============================================================================

-- Sports (Football, Basketball, Tennis, etc.)
CREATE TABLE IF NOT EXISTS sports (
    id SERIAL PRIMARY KEY,
    code VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    outcome_format VARCHAR(50) NOT NULL, -- '1X2', 'MONEYLINE', 'SPREAD', etc.
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Leagues (Premier League, NBA, etc.)
CREATE TABLE IF NOT EXISTS leagues (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    sport_id INTEGER NOT NULL REFERENCES sports(id) ON DELETE CASCADE,
    code VARCHAR(100) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    country VARCHAR(100),
    tier_level INTEGER DEFAULT 1,
    is_active BOOLEAN DEFAULT true,
    metadata JSONB DEFAULT '{}'::JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Competitors (Teams, Players, etc.)
CREATE TABLE IF NOT EXISTS competitors (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    sport_id INTEGER NOT NULL REFERENCES sports(id) ON DELETE CASCADE,
    league_id UUID NOT NULL REFERENCES leagues(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    country VARCHAR(100),
    external_id VARCHAR(100),
    metadata JSONB DEFAULT '{}'::JSONB, -- Logo URL, foundation year, etc.
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Entity Mappings (Bridge external provider IDs to internal IDs)
CREATE TABLE IF NOT EXISTS entity_mappings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    entity_type VARCHAR(50) NOT NULL, -- 'competitor', 'league', 'event', etc.
    internal_id UUID NOT NULL,
    provider_name VARCHAR(100) NOT NULL, -- 'the_odds_api', 'api_sports', etc.
    external_id VARCHAR(255) NOT NULL,
    external_name VARCHAR(255),
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(entity_type, internal_id, provider_name, external_id)
);

-- Events (Matches, Games, etc.)
CREATE TABLE IF NOT EXISTS events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    league_id UUID NOT NULL REFERENCES leagues(id) ON DELETE CASCADE,
    sport_id INTEGER NOT NULL REFERENCES sports(id) ON DELETE CASCADE,
    home_competitor_id UUID NOT NULL REFERENCES competitors(id) ON DELETE CASCADE,
    away_competitor_id UUID NOT NULL REFERENCES competitors(id) ON DELETE CASCADE,
    scheduled_start TIMESTAMP WITH TIME ZONE NOT NULL,
    is_live BOOLEAN DEFAULT false,
    status VARCHAR(50) DEFAULT 'scheduled', -- 'scheduled', 'live', 'completed', 'cancelled', 'postponed'
    final_result JSONB, -- { "home_score": 2, "away_score": 1, "home_outcome": "win" }
    event_metrics JSONB DEFAULT '{}'::JSONB, -- Sport-specific metrics: xG, pace, etc.
    metadata JSONB DEFAULT '{}'::JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================================
-- ODDS & MARKET DATA
-- ============================================================================

-- Bookmakers (Bet365, DraftKings, etc.)
CREATE TABLE IF NOT EXISTS bookmakers (
    id SERIAL PRIMARY KEY,
    code VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    country VARCHAR(100),
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Odds Snapshots (Time-series snapshot of odds for each outcome)
CREATE TABLE IF NOT EXISTS odds_snapshots (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    event_id UUID NOT NULL REFERENCES events(id) ON DELETE CASCADE,
    bookmaker_id INTEGER NOT NULL REFERENCES bookmakers(id) ON DELETE CASCADE,
    outcome_name VARCHAR(50) NOT NULL, -- '1', 'X', '2', 'Over', 'Under', etc.
    outcome_index SMALLINT, -- Numeric index for consistent ordering
    decimal_odds NUMERIC(6, 3) NOT NULL,
    american_odds INTEGER,
    fractional_odds VARCHAR(20),
    probability_implied NUMERIC(5, 4), -- 1/decimal_odds, before de-vigging
    captured_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    is_live BOOLEAN DEFAULT false
);

-- ============================================================================
-- PREDICTIONS & MODEL OUTPUT
-- ============================================================================

-- Prediction Models (Poisson, Elo, LightGBM, etc.)
CREATE TABLE IF NOT EXISTS prediction_models (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    sport_id INTEGER NOT NULL REFERENCES sports(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    model_type VARCHAR(100) NOT NULL, -- 'poisson_football', 'elo_rating', 'tabular_ml', etc.
    version VARCHAR(50),
    is_active BOOLEAN DEFAULT true,
    hyperparameters JSONB DEFAULT '{}'::JSONB,
    metadata JSONB DEFAULT '{}'::JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Predictions (Probabilistic forecasts for events)
CREATE TABLE IF NOT EXISTS predictions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    event_id UUID NOT NULL REFERENCES events(id) ON DELETE CASCADE,
    model_id UUID NOT NULL REFERENCES prediction_models(id) ON DELETE CASCADE,
    outcome_name VARCHAR(50) NOT NULL,
    probability NUMERIC(5, 4) NOT NULL, -- Model's probability (0.0 - 1.0)
    probability_calibrated NUMERIC(5, 4), -- Post-calibration probability
    confidence NUMERIC(5, 4), -- Model confidence or uncertainty measure
    reasoning JSONB DEFAULT '{}'::JSONB, -- Debug info, feature importances, etc.
    predicted_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================================
-- BACKTESTING & VALUATION
-- ============================================================================

-- Backtest Runs (Simulation sessions)
CREATE TABLE IF NOT EXISTS backtest_runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    model_id UUID NOT NULL REFERENCES prediction_models(id) ON DELETE CASCADE,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    initial_bankroll NUMERIC(12, 2) NOT NULL,
    final_bankroll NUMERIC(12, 2),
    total_profit_loss NUMERIC(12, 2),
    roi NUMERIC(7, 4), -- Return on Investment (percentage)
    win_rate NUMERIC(5, 4), -- Winning predictions / total predictions
    total_predictions INTEGER,
    winning_predictions INTEGER,
    losing_predictions INTEGER,
    max_drawdown NUMERIC(7, 4), -- Maximum peak-to-trough decline
    max_win NUMERIC(12, 2),
    max_loss NUMERIC(12, 2),
    avg_odds NUMERIC(6, 3),
    kelly_fraction NUMERIC(3, 2),
    devig_method VARCHAR(50),
    min_confidence NUMERIC(5, 4),
    max_exposure_pct NUMERIC(5, 2),
    brier_score NUMERIC(5, 4), -- Measure of forecast accuracy
    log_loss NUMERIC(10, 6), -- Cross-entropy loss
    status VARCHAR(50) DEFAULT 'pending', -- 'pending', 'running', 'completed', 'failed'
    error_message TEXT,
    metadata JSONB DEFAULT '{}'::JSONB,
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Backtest Predictions (Detailed records of each prediction in a backtest)
CREATE TABLE IF NOT EXISTS backtest_predictions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    backtest_run_id UUID NOT NULL REFERENCES backtest_runs(id) ON DELETE CASCADE,
    event_id UUID NOT NULL REFERENCES events(id) ON DELETE CASCADE,
    prediction_id UUID REFERENCES predictions(id) ON DELETE SET NULL,
    outcome_name VARCHAR(50) NOT NULL,
    model_probability NUMERIC(5, 4) NOT NULL,
    calibrated_probability NUMERIC(5, 4),
    bookmaker_id INTEGER REFERENCES bookmakers(id) ON DELETE SET NULL,
    decimal_odds NUMERIC(6, 3),
    devigged_probability NUMERIC(5, 4), -- Probability after de-vigging
    expected_value NUMERIC(7, 4), -- EV = (P * Odds) - 1
    stake NUMERIC(10, 2), -- Bet amount using Kelly or fraction thereof
    actual_outcome VARCHAR(50), -- Actual event result
    profit_loss NUMERIC(10, 2),
    closing_line_value NUMERIC(7, 4), -- CLV = (Actual Odds / Model Odds) - 1
    brier_score_component NUMERIC(5, 4), -- (probability - actual)^2
    log_loss_component NUMERIC(10, 6), -- -log(probability) if win, -log(1-probability) if loss
    is_won BOOLEAN,
    metadata JSONB DEFAULT '{}'::JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================================
-- INDEXES FOR PERFORMANCE
-- ============================================================================

-- Competitor lookups
CREATE INDEX idx_competitors_sport_league ON competitors(sport_id, league_id);
CREATE INDEX idx_competitors_name ON competitors USING HASH (name);

-- Event temporal queries
CREATE INDEX idx_events_scheduled_start ON events(scheduled_start DESC);
CREATE INDEX idx_events_league_sport ON events(league_id, sport_id);
CREATE INDEX idx_events_status ON events(status);

-- Entity mappings fast lookup
CREATE INDEX idx_entity_mappings_internal ON entity_mappings(entity_type, internal_id);
CREATE INDEX idx_entity_mappings_external ON entity_mappings(provider_name, external_id);

-- Odds time-series queries
CREATE INDEX idx_odds_snapshots_event_bookmaker ON odds_snapshots(event_id, bookmaker_id);
CREATE INDEX idx_odds_snapshots_captured_at ON odds_snapshots(captured_at DESC);
CREATE INDEX idx_odds_snapshots_is_live ON odds_snapshots(is_live);

-- Predictions lookups
CREATE INDEX idx_predictions_event_model ON predictions(event_id, model_id);
CREATE INDEX idx_predictions_predicted_at ON predictions(predicted_at DESC);

-- Backtest queries
CREATE INDEX idx_backtest_runs_model_dates ON backtest_runs(model_id, start_date, end_date);
CREATE INDEX idx_backtest_runs_status ON backtest_runs(status);
CREATE INDEX idx_backtest_predictions_backtest_event ON backtest_predictions(backtest_run_id, event_id);
CREATE INDEX idx_backtest_predictions_outcome ON backtest_predictions(backtest_run_id, outcome_name);

-- JSONB queries (optional, for specific filters)
CREATE INDEX idx_events_metrics_jsonb ON events USING GIN(event_metrics);
CREATE INDEX idx_competitors_metadata_jsonb ON competitors USING GIN(metadata);
CREATE INDEX idx_odds_snapshots_jsonb ON odds_snapshots USING GIN(metadata);

-- ============================================================================
-- INITIAL DATA
-- ============================================================================

-- Insert default sports
INSERT INTO sports (code, name, outcome_format, description) VALUES
    ('football', 'Football', '1X2', 'Association Football / Soccer'),
    ('basketball', 'Basketball', 'MONEYLINE', 'Basketball'),
    ('tennis', 'Tennis', 'MONEYLINE', 'Tennis'),
    ('ice_hockey', 'Ice Hockey', 'MONEYLINE', 'Ice Hockey')
ON CONFLICT (code) DO NOTHING;

-- Insert default bookmakers
INSERT INTO bookmakers (code, name, country) VALUES
    ('bet365', 'Bet365', 'UK'),
    ('draftkings', 'DraftKings', 'US'),
    ('betfair', 'Betfair', 'UK'),
    ('pinnacle', 'Pinnacle', 'Curacao')
ON CONFLICT (code) DO NOTHING;
