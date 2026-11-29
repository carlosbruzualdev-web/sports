# FASE 3 - MOTORES PREDICTIVOS & BACKTESTING - RESUMEN

## ✅ Completado

### 1. **Interfaz Base de Modelos** (`models/base.py`)

```python
class BaseSportModel(ABC):
    async def train(training_data) → None
    async def predict(event_data) → List[ModelOutput]
    async def calibrate_probabilities() → Dict[str, float]
    def validate_probabilities() → bool
```

**Strategy Pattern**: Todos los modelos heredan de `BaseSportModel` e implementan su lógica específica.

---

### 2. **Tres Modelos Predictivos Implementados**

#### **A. Poisson Football Model** (`models/poisson_model.py`)
Para deportes de baja puntuación (fútbol, hockey, etc.)

```python
class PoissonFootballModel(BaseSportModel):
    # Estima λ (tasa de Poisson) para cada equipo
    # λ_home = attack_strength / away_defense × avg_goals × (1 + home_advantage)
    
    # Usa distribución Poisson para calcular:
    # P(Home Win), P(Draw), P(Away Win)
    
    # Ajustes:
    # - home_advantage: 0.4 goles promedio
    # - max_goals: 10 (trunca distribución)
    # - Iterative EM-like training
```

**Outcomes**: "1" (Local gana), "X" (Empate), "2" (Visitante gana)

#### **B. Elo Rating Model** (`models/elo_model.py`)
Para mercados 2-vías (baloncesto, tenis, etc.)

```python
class EloRatingModel(BaseSportModel):
    # Ratings dinámicos que cambian con cada partido
    # P(Win) = 1 / (1 + 10^(-(R1 - R2)/400))
    
    # Ajustes:
    # - K-factor: 32 (velocidad de actualización)
    # - home_advantage_rating: +50 puntos
    # - Initial rating: 1500
```

**Outcomes**: "H" (Local), "A" (Visitante)

#### **C. LightGBM Tabular ML Model** (`models/ml_model.py`)
Flexible para cualquier deporte y formato de outcomes

```python
class TabularMLModel(BaseSportModel):
    # Usa características del evento (event_metrics)
    # LightGBM multi-class para 3+ outcomes
    # 
    # Entrada: {home_xg: 1.5, away_xg: 0.8, home_pace: 98.5, ...}
    # Salida: Probabilidades calibradas
    
    # Capacidades:
    # - Feature importance tracking
    # - Multi-class classification
    # - 100 boosting rounds
```

---

### 3. **Utilidades Matemáticas**

#### **A. Probability Utilities** (`utils/probability.py`)

**De-Vigging (Remover Margen de Casa)**:
```python
# Multiplicative (default)
p_true = p_implied / sum(p_implied)

# Shin (más sofisticado)
z = sqrt(sum(1/p_i)^2 - n) / (n - 1)
p_true = z / (1/p_i * (z + 1))
```

**Calibración**:
- Temperature scaling
- Platt scaling
- Isotonic regression (framework ready)

**Métricas de Precisión**:
- **Brier Score**: (1/N) * sum((p_i - y_i)^2) [0 = perfecto, 1 = peor]
- **Log-Loss**: -(1/N) * sum(y_i * log(p_i) + (1-y_i) * log(1-p_i))
- **CLV**: (Closing_Odds / Model_Odds) - 1 [promedio > 0 = modelo bueno]
- **ROI**: Total_P&L / Total_Staked
- **Win Rate**: Wins / Total

#### **B. Kelly Criterion** (`utils/kelly.py`)

```python
# Full Kelly
f* = (b*p - q) / b

# Fracción Kelly (conservative)
Stake = Bankroll × f* × kelly_fraction

# Exemplo:
# - Odds: 2.5, Prob: 0.60
# - f* = (1.5 × 0.60 - 0.40) / 1.5 = 0.333 (33.3%)
# - Quarter Kelly = 33.3% × 0.25 = 8.3%
```

**Con Límites de Exposición**:
```python
stake = KellyCriterion.calculate_stake(
    bankroll=10000,
    kelly_full=0.333,
    kelly_fraction=0.25,  # Quarter Kelly
    max_exposure_pct=5.0   # Max 5% per bet
)
```

**Max Drawdown**:
```python
drawdown = running_max - current / running_max
max_drawdown = min(all_drawdowns)
```

---

### 4. **Servicio de Predicciones** (`services/prediction_service.py`)

```python
class PredictionService:
    async def generate_prediction(
        event_id, model, event_data, min_confidence
    ) → List[Prediction]
    
    async def get_predictions_for_event(event_id) → List[Prediction]
    
    async def find_ev_opportunities(
        event_id, min_ev=0.05
    ) → List[{
        prediction_id, outcome, model_prob,
        bookmaker, odds, devigged_prob, ev
    }]
```

**Flujo**:
1. Modelo genera predicciones crudas
2. Validar probabilidades (suma a 1.0)
3. Calibrar (ej. temperature scaling)
4. Almacenar en BD

**EV+ Detection**:
```
Para cada predicción:
  - De-vig cuotas del bookmaker
  - EV = (P_model × Odds) - 1
  - Si EV > 0.05 (5%) → Oportunidad
  - Ordenar por EV descendente
```

---

### 5. **Servicio de Backtesting** (`services/backtest_service.py`)

```python
class BacktestService:
    async def run_backtest(
        backtest_run_id, start_date, end_date, model_id,
        initial_bankroll, kelly_fraction, min_confidence,
        max_exposure_pct, devig_method
    ) → BacktestRunRead
```

**Garantías de Integridad Temporal**:
- Solo eventos completados
- Ordenamiento cronológico
- Cuotas capturadas ANTES del evento
- Resultados DESPUÉS del evento
- ❌ Sin data leakage

**Proceso**:
1. For each event (in order):
   - Get predictions made before event
   - Get odds available at prediction time
   - Wait for actual result
   - Calculate P&L, CLV, Brier, Log-Loss
2. Aggregate metrics:
   - Final Bankroll
   - Total P&L
   - ROI
   - Win Rate
   - Max Drawdown
   - Avg CLV
   - Brier Score
   - Log-Loss

**Staking**:
```
kelly_full = (b*p - q) / b
stake = bankroll × kelly_full × kelly_fraction
stake = clamp(stake, 0, bankroll × max_exposure_pct)
```

**Outcomes**:
- ✅ PENDING → RUNNING → COMPLETED
- ❌ PENDING → FAILED (si error)

---

### 6. **API Endpoints**

#### **Predictions**
```
GET  /v1/predictions?event_id=...&model_id=...&limit=50
GET  /v1/predictions/{event_id}/ev-opportunities?min_ev=0.05
```

**Response**:
```json
{
  "event_id": "uuid",
  "opportunities": [
    {
      "prediction_id": "uuid",
      "outcome": "1",
      "model_probability": 0.60,
      "bookmaker": "Bet365",
      "decimal_odds": 2.5,
      "devigged_probability": 0.57,
      "expected_value": 0.075
    }
  ]
}
```

#### **Backtesting**
```
POST /v1/backtest/runs
GET  /v1/backtest/runs/{backtest_id}
GET  /v1/backtest/runs?model_id=...&status=completed
```

**POST Body**:
```json
{
  "name": "Poisson EPL Test",
  "model_id": "uuid",
  "start_date": "2024-08-01T00:00:00Z",
  "end_date": "2024-10-31T23:59:59Z",
  "initial_bankroll": 10000,
  "kelly_fraction": 0.25,
  "devig_method": "multiplicative",
  "min_confidence": 0.55,
  "max_exposure_pct": 5.0
}
```

**Response** (BacktestRunRead):
```json
{
  "id": "uuid",
  "name": "Poisson EPL Test",
  "status": "completed",
  "final_bankroll": 10850,
  "total_profit_loss": 850,
  "roi": 0.085,
  "win_rate": 0.58,
  "total_predictions": 50,
  "winning_predictions": 29,
  "losing_predictions": 21,
  "max_drawdown": 0.082,
  "max_win": 250,
  "max_loss": -150,
  "avg_odds": 2.15,
  "brier_score": 0.19,
  "log_loss": 0.42,
  "started_at": "2024-11-29T10:00:00Z",
  "completed_at": "2024-11-29T10:15:30Z"
}
```

---

## 📊 Estadísticas

| Categoría | Cantidad |
|-----------|----------|
| Modelos | 3 (Poisson, Elo, ML) |
| Utilities | 2 (Probability, Kelly) |
| Servicios | 2 (Prediction, Backtest) |
| Rutas API | 2 (Predictions, Backtest) |
| Líneas de código | ~1,500 |

---

## 🧪 Testing

### Verificación de Probabilidades

```python
# Valid probabilities
probs = {"1": 0.40, "X": 0.30, "2": 0.30}
assert model.validate_probabilities(probs) == True

# Invalid (doesn't sum to 1.0)
probs = {"1": 0.40, "X": 0.30, "2": 0.20}
assert model.validate_probabilities(probs) == False
```

### Kelly Criterion

```python
# Odds: 2.5, Prob: 0.60
kelly = KellyCriterion.calculate_kelly_fraction(0.60, 2.5)
# kelly ≈ 0.333 (33.3%)

# Quarter Kelly
stake = KellyCriterion.apply_kelly_fraction(0.333, kelly_fraction=0.25)
# stake ≈ 0.083 (8.3%)
```

### De-Vigging

```python
# Bookmaker odds (con margen)
odds = {"1": 1.80, "X": 3.50, "2": 4.00}
implied_probs = DeVigging.implied_from_odds(odds)
# {"1": 0.556, "X": 0.286, "2": 0.250}
# suma = 1.092 (9.2% margen)

devigged = DeVigging.multiplicative(implied_probs)
# {"1": 0.509, "X": 0.262, "2": 0.229}
# suma = 1.0 ✓
```

---

## 🔄 Próximos Pasos (Fase 4-5)

### Fase 4: Frontend & Dashboards
- [ ] Next.js dashboard para predicciones
- [ ] Visualización de backtests
- [ ] Tracking de bankroll en tiempo real
- [ ] Alertas de oportunidades EV+

### Fase 5: Workers & Automation
- [ ] Celery workers para ingesta de cuotas
- [ ] Scheduled predictions (hourly, daily)
- [ ] Email alerts
- [ ] Notifications en tiempo real

---

## 📚 Documentación

- `docs/ARCHITECTURE.md` - Diagramas y flujos
- `docs/FASE_2_SUMMARY.md` - APIs y servicios
- `docs/FASE_3_SUMMARY.md` - Este archivo
- Docstrings completos en cada clase/función

---

**Estado**: FASE 3 ✅ COMPLETADA | Siguiente: FASE 4 (Frontend) 🚀
