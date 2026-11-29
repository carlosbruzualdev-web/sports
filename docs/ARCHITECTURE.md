# Sports Betting Platform MVP - Architecture Overview

## System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           SPORTS BETTING PLATFORM MVP                        │
└─────────────────────────────────────────────────────────────────────────────┘

                              ┌──────────────────┐
                              │   Frontend       │
                              │   (Next.js)      │
                              │   Phase 2        │
                              └────────┬─────────┘
                                       │
                                       │ HTTP/REST
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           FastAPI Backend (port 8000)                        │
│  ┌────────────────────────────────────────────────────────────────────────┐  │
│  │                      API Routes (v1)                                   │  │
│  │  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌──────────────┐  │  │
│  │  │  Sports     │ │  Leagues     │ │  Competitors │ │  Events      │  │  │
│  │  │  Endpoints  │ │  Endpoints   │ │  Endpoints   │ │  Endpoints   │  │  │
│  │  └──────────────┘ └──────────────┘ └──────────────┘ └──────────────┘  │  │
│  │  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐                   │  │
│  │  │  Odds       │ │  Predictions │ │  Backtest    │                   │  │
│  │  │  Endpoints  │ │  Endpoints   │ │  Endpoints   │                   │  │
│  │  └──────────────┘ └──────────────┘ └──────────────┘                   │  │
│  └────────────────────────────────────────────────────────────────────────┘  │
│                                    │                                         │
│  ┌────────────────────────────────▼──────────────────────────────────────┐   │
│  │                      Services Layer (Business Logic)                   │   │
│  │  ┌───────────────────┐ ┌──────────────┐ ┌──────────────────────┐     │   │
│  │  │  Sport Service    │ │  ORM Service │ │  Mapping Service     │     │   │
│  │  └───────────────────┘ └──────────────┘ └──────────────────────┘     │   │
│  │  ┌────────────────────────┐ ┌───────────────────────────────────┐    │   │
│  │  │  Prediction Service    │ │  Backtest Service                 │    │   │
│  │  │  - Calibration         │ │  - Run simulations                │    │   │
│  │  │  - De-vigging          │ │  - Calculate metrics              │    │   │
│  │  │  - EV Calculation      │ │  - Track CLV, Brier, Log-Loss    │    │   │
│  │  └────────────────────────┘ └───────────────────────────────────┘    │   │
│  └────────────────────────────────────────────────────────────────────────┘   │
│                                    │                                         │
│  ┌────────────────────────────────▼──────────────────────────────────────┐   │
│  │                   SQLAlchemy ORM Layer (Async)                        │   │
│  │  - Models: Sport, League, Competitor, Event, Odds, Prediction, etc. │   │
│  │  - Async session management (asyncpg driver)                         │   │
│  │  - Relationship definitions and cascading                            │   │
│  └────────────────────────────────────────────────────────────────────────┘   │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │
                                       │ SQL
                                       ▼
                           ┌────────────────────────┐
                           │  PostgreSQL 16         │
                           │  (port 5432)           │
                           │  ┌──────────────────┐  │
                           │  │ Core Tables      │  │
                           │  │ - sports         │  │
                           │  │ - leagues        │  │
                           │  │ - competitors    │  │
                           │  │ - events         │  │
                           │  │ - entity_mappings│  │
                           │  │                  │  │
                           │  │ Market Data      │  │
                           │  │ - bookmakers     │  │
                           │  │ - odds_snapshots │  │
                           │  │                  │  │
                           │  │ Predictions      │  │
                           │  │ - prediction_model│ │
                           │  │ - predictions    │  │
                           │  │                  │  │
                           │  │ Backtesting      │  │
                           │  │ - backtest_runs  │  │
                           │  │ - backtest_pred..│  │
                           │  │                  │  │
                           │  │ Indexes (optimiz)│  │
                           │  │ - temporal       │  │
                           │  │ - lookups        │  │
                           │  │ - JSONB queries  │  │
                           │  └──────────────────┘  │
                           └────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│                        External Data Sources (Phase 2)                       │
│  ┌──────────────────────┐  ┌──────────────────────┐  ┌──────────────────┐  │
│  │  The Odds API        │  │  API-Sports          │  │  Other Providers │  │
│  │  (Odds data)         │  │  (Stats & results)   │  │  (If needed)     │  │
│  └──────────────────────┘  └──────────────────────┘  └──────────────────┘  │
│          │                        │                           │             │
│          └────────────┬───────────┴──────────────┬────────────┘             │
│                       │                          │                         │
│           ┌───────────▼──────────────────────────▼───────────┐              │
│           │  Entity Mapping Bridge                           │              │
│           │  (Normalize external IDs → internal UUIDs)       │              │
│           └───────────────────────────────────────────────────┘             │
│                       │                                                     │
│                       └─────────────────────────────────────────────────────┘
└─────────────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│                        Task Queue & Workers (Phase 6)                       │
│  ┌──────────────────────┐  ┌──────────────────────┐                        │
│  │  Redis Cache         │  │  Celery Workers      │                        │
│  │  (Broker)            │  │  - Odds ingestion    │                        │
│  │  (port 6379)         │  │  - Prediction gen    │                        │
│  └──────────────────────┘  │  - Backtest runs     │                        │
│                            └──────────────────────┘                        │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Data Flow: Prediction & Backtesting

```
INPUT: Raw Event Data + Odds
       │
       ▼
┌─────────────────────────────────────────┐
│  1. Fetch Market Data                   │
│     - Event scheduling                  │
│     - Current odds from bookmakers       │
│     - Historical odds snapshots          │
└──────────────┬──────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────┐
│  2. Enrich Event Metrics                │
│     - Sport-specific stats (xG, etc.)   │
│     - Competitor form/ELO                │
│     - JSONB storage per sport            │
└──────────────┬──────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────┐
│  3. Model Prediction                    │
│     ┌─────────────────────────────────┐ │
│     │ Select Strategy                 │ │
│     │ - PoissonFootballModel          │ │
│     │ - EloRatingModel                │ │
│     │ - TabularMLModel (LightGBM)     │ │
│     └────────────┬────────────────────┘ │
│                  │                       │
│                  ▼                       │
│     ┌─────────────────────────────────┐ │
│     │ Generate Probabilities          │ │
│     │ P(Home Win), P(Draw), P(Away)   │ │
│     └────────────┬────────────────────┘ │
└──────────────────┼──────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────┐
│  4. Calibrate Probabilities             │
│     - Adjust for model bias             │
│     - Temperature scaling                │
│     → P_calibrated                       │
└──────────────┬──────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────┐
│  5. De-Vig Bookmaker Odds               │
│     - Remove margin from market         │
│     - Multiplicative or Shin method     │
│     → P_devigged_per_bookmaker          │
└──────────────┬──────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────┐
│  6. Calculate Expected Value (EV)       │
│     ┌────────────────────────────────┐  │
│     │ For each Bookmaker:            │  │
│     │                                │  │
│     │ EV = (P_devigged × Odds) - 1   │  │
│     │                                │  │
│     │ If EV > 0: POSITIVE VALUE ✓   │  │
│     │ If EV < 0: SKIP BET            │  │
│     └────────────┬───────────────────┘  │
└──────────────────┼──────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────┐
│  7. Kelly Criterion Staking             │
│     ┌────────────────────────────────┐  │
│     │ For EV+ Opportunities:         │  │
│     │                                │  │
│     │ Kelly% = EV / (Odds - 1)       │  │
│     │ Stake = Bankroll × Kelly%     │  │
│     │       × KELLY_FRACTION         │  │
│     │       (e.g., 0.25 = 1/4 Kelly)│  │
│     │                                │  │
│     │ Safety Checks:                 │  │
│     │ - Min confidence met? ✓        │  │
│     │ - Max exposure OK? ✓           │  │
│     │ - Bankroll sufficient? ✓       │  │
│     └────────────┬───────────────────┘  │
└──────────────────┼──────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────┐
│  8. Store Prediction & Wait for Result  │
│     - Save to `predictions` table       │
│     - Track odds at time of pred        │
│     - Store reasoning (feature imp.)    │
└──────────────┬──────────────────────────┘
               │
               ▼
         [TIME PASSES - EVENT OCCURS]
               │
               ▼
┌─────────────────────────────────────────┐
│  9. Record Actual Outcome               │
│     - Fetch result from API-Sports      │
│     - Update `events.final_result`      │
│     - Update `events.status`            │
└──────────────┬──────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────┐
│  10. Backtesting Metrics (Post-Event)   │
│      ┌─────────────────────────────────┐│
│      │ Profit/Loss                     ││
│      │ P/L = Stake × (Odds - 1)        ││
│      │      if correct, else -Stake    ││
│      └─────────────────────────────────┘│
│      ┌─────────────────────────────────┐│
│      │ Closing Line Value (CLV)        ││
│      │ CLV = (Actual_Odds /            ││
│      │        Model_Odds) - 1          ││
│      │ Avg CLV > 0 = good model        ││
│      └─────────────────────────────────┘│
│      ┌─────────────────────────────────┐│
│      │ Brier Score                     ││
│      │ BS = (P - Actual)^2             ││
│      │ Lower is better                 ││
│      └─────────────────────────────────┘│
│      ┌─────────────────────────────────┐│
│      │ Log-Loss                        ││
│      │ LL = -log(P) if win            ││
│      │    = -log(1-P) if loss         ││
│      │ Lower is better                 ││
│      └─────────────────────────────────┘│
│      ┌─────────────────────────────────┐│
│      │ ROI & Win Rate                  ││
│      │ ROI = Total_P&L / Staked        ││
│      │ WR = Wins / Total               ││
│      └─────────────────────────────────┘│
│      ┌─────────────────────────────────┐│
│      │ Maximum Drawdown                ││
│      │ Largest peak-to-trough decline  ││
│      │ in running bankroll             ││
│      └─────────────────────────────────┘│
│      ┌─────────────────────────────────┐│
│      │ All metrics stored in           ││
│      │ `backtest_predictions` table    ││
│      └─────────────────────────────────┘│
└──────────────┬──────────────────────────┘
               │
               ▼
         OUTPUT: Performance Report
         - Win rate: 55%
         - ROI: +12.5%
         - Avg CLV: +2.3%
         - Brier Score: 0.19
         - Max Drawdown: -8.2%
```

---

## Database Schema: Relationships

```
┌──────────────┐
│   sports     │
│   ┌────────┐ │
│   │   id   │◄├─────────────────┐
│   │  code  │ │                 │
│   │  name  │ │                 │
│   └────────┘ │        ┌────────┴──────────────────────────┐
└──────────────┘        │                                   │
       △                │                                   │
       │          ┌─────────────┐                    ┌──────────────┐
       │          │  leagues    │                    │  competitors │
       │          │  ┌────────┐ │                    │  ┌────────┐  │
       └──────────┼─►│sport_id│ │                    │  │sport_id│  │
                  │  │  code  │ │                    │  │league..│  │
                  │  │  name  │ │◄────────┐          │  │  name  │  │
                  │  └────────┘ │         │          │  └───┬────┘  │
                  │             │    ┌────────────┐  │      │       │
                  └─────────────┘    │   events   │  │      │       │
                        △            │  ┌──────┐  │  │      │       │
                        │            │  │league│  │  │      │       │
                        │            │  │  id  │  │  │      │       │
                        │            │  │home_ │  │  │      │       │
                        └────────────┼─►│comp. │  │◄─┘      │       │
                                    │  │  id  │  │          │       │
                                    │  │away_ │  │          │       │
                                    │  │comp. │  │◄─────────┘       │
                                    │  │  id  │  │                  │
                                    │  │schedu│  │                  │
                                    │  │led.. │  │                  │
                                    │  └──────┘  │                  │
                                    └────────────┘                  │
                                          △                         │
                                          │                         │
                       ┌──────────────────┘                         │
                       │                                            │
                  ┌────────────────┐    ┌────────────────────┐     │
                  │ entity_mappings │    │ odds_snapshots     │     │
                  │ ┌────────────┐  │    │ ┌──────────────┐   │     │
                  │ │entity_type │  │    │ │  event_id    │◄──┘     │
                  │ │internal_id │  │    │ │bookmaker_id  │         │
                  │ │provider_name│ │    │ │ outcome_name │         │
                  │ │external_id │  │    │ │decimal_odds  │         │
                  │ └────────────┘  │    │ └──────────────┘         │
                  └────────────────┘    └────────────────────┘      │
                                                                    │
                       ┌────────────────────────────────────────────┘
                       │
                  ┌────┴──────────────┐
                  │  predictions      │
                  │  ┌────────────┐   │
                  │  │  event_id  │   │
                  │  │  model_id  │   │
                  │  │outcome_name│   │
                  │  │probability │   │
                  │  │confidence  │   │
                  │  └────────────┘   │
                  └────┬──────────────┘
                       │
                       ▼
              ┌────────────────────────┐
              │prediction_models       │
              │ ┌────────────────────┐ │
              │ │ sport_id           │ │
              │ │ name               │ │
              │ │ model_type         │ │
              │ │ hyperparameters    │ │
              │ └────────────────────┘ │
              └────────┬───────────────┘
                       │
                       ▼
              ┌────────────────────────┐
              │ backtest_runs          │
              │ ┌────────────────────┐ │
              │ │ model_id           │ │
              │ │ start_date         │ │
              │ │ end_date           │ │
              │ │ initial_bankroll   │ │
              │ │ final_bankroll     │ │
              │ │ roi                │ │
              │ │ win_rate           │ │
              │ │ max_drawdown       │ │
              │ │ brier_score        │ │
              │ │ log_loss           │ │
              │ └────────────────────┘ │
              └────────┬───────────────┘
                       │
                       ▼
              ┌──────────────────────────────┐
              │ backtest_predictions         │
              │ ┌──────────────────────────┐ │
              │ │ backtest_run_id          │ │
              │ │ event_id                 │ │
              │ │ outcome_name             │ │
              │ │ model_probability        │ │
              │ │ decimal_odds             │ │
              │ │ devigged_probability     │ │
              │ │ expected_value           │ │
              │ │ stake                    │ │
              │ │ profit_loss              │ │
              │ │ closing_line_value       │ │
              │ │ brier_score_component    │ │
              │ │ log_loss_component       │ │
              │ │ is_won                   │ │
              │ └──────────────────────────┘ │
              └──────────────────────────────┘
```

---

## Module Dependencies

```
app/
├── main.py                      # FastAPI app factory
│   └── depends on: core.config, db.database
│
├── core/
│   ├── config.py               # Settings (env vars)
│   └── __init__.py
│
├── db/
│   ├── database.py             # SQLAlchemy setup, session factory
│   │   └── depends on: core.config
│   ├── models.py               # ORM models
│   │   └── depends on: db.database (Base)
│   └── __init__.py
│
├── schemas/
│   ├── base.py                 # Pydantic v2 schemas
│   │   └── depends on: (no internal deps)
│   └── __init__.py
│
├── services/                   # Business logic (Phase 2)
│   ├── sport_service.py        # CRUD ops for sports
│   ├── odds_service.py         # Odds management
│   ├── prediction_service.py   # Predictions & valuation
│   │   └── depends on: db.models, schemas
│   ├── backtest_service.py     # Backtesting logic
│   │   └── depends on: db.models, prediction_service
│   └── __init__.py
│
├── api/
│   ├── v1/
│   │   ├── routes/
│   │   │   ├── sports.py      # GET /v1/sports, POST, etc.
│   │   │   ├── events.py      # GET /v1/events, POST, etc.
│   │   │   ├── predictions.py # GET /v1/predictions
│   │   │   ├── backtest.py    # POST /v1/backtest/runs
│   │   │   └── __init__.py
│   │   └── __init__.py
│   └── __init__.py
│       └── depends on: services, schemas, db
│
├── utils/
│   ├── kelly.py               # Kelly Criterion calc (Phase 3)
│   ├── devigging.py           # De-vigging logic (Phase 3)
│   ├── validators.py          # Custom Pydantic validators
│   └── __init__.py
│
└── __init__.py
```

---

## Key Design Decisions

### 1. **Sport-Agnostic Core**

- All `events`, `predictions`, `backtest_predictions` work for any sport
- Sport-specific data stored in JSONB columns (`event_metrics`)
- Flexible outcome naming ('1', 'X', '2' for football; 'H', 'A' for basketball, etc.)

**Rationale:** Avoid duplicating tables per sport; scale cleanly to 10+ sports with minimal schema changes.

---

### 2. **Entity Mapping Bridge**

```
entity_mappings table
├── Provider 1: The Odds API
│   └── external_id: 12345 → internal_id: UUID-abc
├── Provider 2: API-Sports
│   └── external_id: 999 → internal_id: UUID-abc
└── Competitor name normalizes to single row
```

**Rationale:** Different APIs use different IDs for same entity; central mapping eliminates duplication and simplifies merges.

---

### 3. **Flexible Metrics via JSONB**

```sql
events.event_metrics = {
  "xG": 1.8,
  "shots_on_target": 4,
  "possession_pct": 52,
  "pass_accuracy": 78
}
```

**Rationale:** No need to alter schema when adding sport-specific stats; enables rapid experimentation.

---

### 4. **Universal De-Vigging & Valuation**

All predictions → Calibration → De-vigging → EV → Kelly

**Rationale:** Consistent treatment across sports; auditable pipeline with clear math.

---

### 5. **Async-First Backend**

- `asyncpg` driver for concurrent database I/O
- FastAPI with async routes
- Pydantic v2 for validation

**Rationale:** Handle high load (many API calls, odds updates) without blocking; scales to workers.

---

### 6. **Time-Series Integrity in Backtesting**

- Odds snapshots timestamped (`captured_at`)
- Predictions timestamped (`predicted_at`)
- No data leakage: use only past data for prediction

**Rationale:** Accurate backtest results; prevent overfitting to future data.

---

## Next Phase: API Implementation (Phase 2)

```python
# Example route structure (to implement)

@router.get("/v1/sports")
async def list_sports(session: AsyncSession = Depends(get_session)):
    return await SportService(session).list_all()

@router.post("/v1/backtest/runs")
async def create_backtest(
    request: BacktestRunCreate,
    session: AsyncSession = Depends(get_session)
):
    return await BacktestService(session).run_backtest(request)

@router.get("/v1/predictions/{event_id}")
async def get_predictions(
    event_id: UUID,
    session: AsyncSession = Depends(get_session)
):
    return await PredictionService(session).get_by_event(event_id)
```

---

**Architecture Document** | *v0.1 | 2026-11-29*
