# Sports Betting Platform MVP - Backend & Infrastructure Setup

## Project Structure

```
sports_betting_platform/
├── backend/                    # FastAPI backend application
│   ├── app/
│   │   ├── db/                 # Database layer (SQLAlchemy, models)
│   │   ├── models/             # (Placeholder for domain models)
│   │   ├── schemas/            # Pydantic schemas for validation
│   │   ├── services/           # Business logic layer
│   │   ├── api/
│   │   │   └── v1/routes/      # API endpoints
│   │   ├── core/               # Configuration and utilities
│   │   └── utils/              # Helper functions
│   ├── tests/                  # Test suite
│   ├── migrations/             # Alembic migrations
│   ├── requirements.txt        # Python dependencies
│   └── main.py                 # FastAPI entry point
├── frontend/                   # Next.js frontend (to implement in Phase 2)
├── docker/
│   ├── app/Dockerfile          # Backend container
│   └── postgres/init.sql       # PostgreSQL schema initialization
├── docker-compose.yml          # Service orchestration
├── .env.example                # Environment template
├── README.md                   # Project documentation
└── docs/                       # Architecture & design docs
```

## Technology Stack

| Component | Technology | Version |
|-----------|-----------|---------|
| **API Framework** | FastAPI | 0.104.1 |
| **Database** | PostgreSQL | 16 |
| **ORM** | SQLAlchemy | 2.0.23 |
| **Async Driver** | asyncpg | 0.29.0 |
| **Data Processing** | Pandas, NumPy | 2.1.3, 1.26.2 |
| **ML/Analytics** | Scikit-learn, LightGBM, SciPy | Latest stable |
| **Containerization** | Docker & Docker Compose | Latest |
| **Frontend** | Next.js (Phase 2) | 14+ |

## Quick Start

### Prerequisites

- **Docker & Docker Compose** installed
- **Git** for version control
- **.env file** (copy from `.env.example`)

### Setup & Run

#### 1. Clone & Configure

```bash
# Navigate to project root
cd sports_betting_platform

# Copy environment template
cp .env.example .env

# Update .env with your API keys
# THE_ODDS_API_KEY=your_key_here
# API_SPORTS_KEY=your_key_here
```

#### 2. Start Services

```bash
# Build and start containers
docker-compose up -d

# Verify services are running
docker-compose ps
```

Output should show:
- `sbp_postgres` (healthy)
- `sbp_api` (running)

#### 3. Verify Database

```bash
# Access PostgreSQL
docker-compose exec postgres psql -U sbp_user -d sports_betting_platform

# List tables
\dt

# Check schema
\d events
```

#### 4. Test API

```bash
# Health check
curl http://localhost:8000/health

# Should return: {"status": "healthy", "version": "0.1.0"}
```

#### 5. View Logs

```bash
# API logs
docker-compose logs -f api

# Database logs
docker-compose logs -f postgres

# All services
docker-compose logs -f
```

### Development Workflow

#### Hot Reload

Backend changes automatically reload thanks to `--reload` flag in docker-compose.yml:

```bash
# Edit a file
# Changes are live immediately (FastAPI reloads)

# Check logs
docker-compose logs -f api
```

#### Database Migrations (Alembic - Phase 2)

```bash
# Create migration after schema changes
docker-compose exec api alembic revision --autogenerate -m "description"

# Apply migrations
docker-compose exec api alembic upgrade head
```

#### Running Tests

```bash
# Install test dependencies (if running locally)
pip install -r requirements.txt

# Run pytest
pytest backend/tests -v --cov

# Or via Docker
docker-compose exec api pytest -v
```

### Stopping Services

```bash
# Stop all containers (data persists)
docker-compose down

# Stop and remove all data
docker-compose down -v
```

---

## Database Schema Overview

### Core Entities (Sport-Agnostic)

| Table | Purpose |
|-------|---------|
| `sports` | Sport definitions (Football, Basketball, etc.) |
| `leagues` | League definitions per sport |
| `competitors` | Teams/Players per league |
| `events` | Matches/Games with scheduling and results |
| `entity_mappings` | Bridge external provider IDs to internal IDs |

### Market Data

| Table | Purpose |
|-------|---------|
| `bookmakers` | Sportsbook definitions |
| `odds_snapshots` | Time-series snapshot of odds per outcome |

### Predictions & Models

| Table | Purpose |
|-------|---------|
| `prediction_models` | Model definitions (Poisson, Elo, ML, etc.) |
| `predictions` | Probabilistic forecasts per event |

### Backtesting & Valuation

| Table | Purpose |
|-------|---------|
| `backtest_runs` | Simulation sessions with performance metrics |
| `backtest_predictions` | Detailed records per prediction in backtest (EV, Kelly stake, CLV, etc.) |

### Key Indexes

- **Temporal**: `idx_events_scheduled_start`, `idx_odds_snapshots_captured_at`
- **Lookups**: `idx_entity_mappings_external`, `idx_competitors_name`
- **Analysis**: `idx_backtest_predictions_backtest_event`
- **JSONB**: `idx_events_metrics_jsonb` (for sport-specific metrics)

---

## Environment Variables

See `.env.example` for all available options:

### Critical Variables

```bash
# Database connection
DATABASE_URL=postgresql+asyncpg://sbp_user:sbp_password@postgres:5432/sports_betting_platform

# External API keys
THE_ODDS_API_KEY=your_key
API_SPORTS_KEY=your_key

# Risk Management
KELLY_FRACTION=0.25        # Quarter Kelly for conservative betting
MAX_EXPOSURE_PCT=5         # Max 5% bankroll per event
MIN_CONFIDENCE=0.55        # Only bet if confidence >= 55%

# Probability De-Vigging
DEVIG_METHOD=multiplicative  # 'multiplicative' or 'shin'

# Backtesting
INITIAL_BANKROLL=10000
MIN_ROI_THRESHOLD=-0.05
```

---

## Architecture Principles

### 1. Sport-Agnostic Core

All entities (`events`, `predictions`, `backtest_predictions`) work for any sport (football, basketball, tennis, etc.).

### 2. Multi-API Mapping

`entity_mappings` table bridges external provider IDs:

```
The Odds API    →  Internal ID  ←  API-Sports
team_id: 12345     competitor_id    team_id: 999
           ✓               ✓                ✓
```

### 3. Flexible Metrics via JSONB

Sport-specific stats in `events.event_metrics` JSONB column:

```json
{
  "football": {"xG": 1.8, "shots_on_target": 4},
  "basketball": {"pace": 98.5, "rebounds": 42},
  "tennis": {"first_serve_pct": 65, "break_points": 3}
}
```

### 4. Modular Prediction Models (Strategy Pattern)

Base class: `BaseSportModel`

Implementations:
- `PoissonFootballModel` - For low-scoring sports
- `EloRatingModel` - For 2-way (win/loss) markets
- `TabularMLModel` - LightGBM ensemble for multi-outcome

### 5. Universal Valuation Layer

All predictions go through:
1. **Calibration**: Adjust raw model probabilities
2. **De-vigging**: Remove bookmaker margin (multiplicative or Shin method)
3. **EV Calculation**: $EV = (P_{devigged} \times \text{Odds}) - 1$
4. **Kelly Staking**: $\text{Stake} = \frac{\text{Bankroll} \times EV}{(Odds - 1)} \times \text{Kelly Fraction}$
5. **Backtesting Metrics**: CLV, Brier Score, Log-Loss, ROI, Max Drawdown

---

## Next Steps (Phase 2 & Beyond)

### Phase 2: API & Data Ingestion

- [ ] Implement endpoints for CRUD operations (sports, leagues, events, etc.)
- [ ] Build data pipeline to fetch odds from The Odds API
- [ ] Implement entity mapping & normalization
- [ ] Add event result fetching from API-Sports

### Phase 3: Prediction Models

- [ ] Implement `BaseSportModel` abstract class
- [ ] Build `PoissonFootballModel`
- [ ] Build `EloRatingModel`
- [ ] Build `TabularMLModel` (LightGBM)
- [ ] Add probability calibration layer
- [ ] Add de-vigging (multiplicative & Shin)

### Phase 4: Backtesting Engine

- [ ] Implement historical odds fetching
- [ ] Build Kelly criterion calculator
- [ ] Build backtest runner with time-series integrity
- [ ] Calculate all metrics (CLV, Brier, Log-Loss, Drawdown, ROI)
- [ ] Add data leakage prevention

### Phase 5: Frontend & Dashboards

- [ ] Next.js dashboard for predictions
- [ ] Real-time odds monitoring
- [ ] Backtest result visualizations
- [ ] Bankroll tracking & risk metrics

### Phase 6: Workers & Automation

- [ ] Async task queue (Celery + Redis)
- [ ] Scheduled odds ingestion
- [ ] Batch prediction generation
- [ ] Email alerts for EV+ opportunities

---

## Troubleshooting

### Database Connection Error

```bash
# Check database logs
docker-compose logs postgres

# Verify connection
docker-compose exec postgres psql -U sbp_user -d sports_betting_platform -c "SELECT 1"
```

### API Won't Start

```bash
# Check for syntax errors in Python
docker-compose logs api

# Rebuild container
docker-compose up -d --build api
```

### Port Already in Use

```bash
# Postgres on 5432
lsof -i :5432 | grep LISTEN
kill -9 <PID>

# API on 8000
lsof -i :8000 | grep LISTEN
kill -9 <PID>
```

---

## Contributing

1. Create a feature branch: `git checkout -b feature/my-feature`
2. Make changes and test locally
3. Commit with clear messages
4. Push and create a PR
5. After merge, delete branch

---

## License

MIT (placeholder)

---

**Last Updated**: 2026-11-29
**Status**: Phase 1 ✅ (Infrastructure & Schema), Phase 2 🚀 (Ready to start)
# proyecto-analitica-deportiva
