# FASE 2 - API & SERVICES - RESUMEN

## ✅ Completado

### 1. **Servicios CRUD** (7 servicios)

#### `sport_service.py`
- ✅ Create, Get (by ID/code), List, Update, Delete
- ✅ Soft delete via `is_active`
- ✅ Query filtering

#### `league_service.py`
- ✅ CRUD completo
- ✅ Filtrado por sport
- ✅ Búsqueda por código

#### `competitor_service.py`
- ✅ CRUD completo
- ✅ Búsqueda por liga y deporte
- ✅ Búsqueda por nombre + liga

#### `event_service.py`
- ✅ CRUD completo
- ✅ Filtrado por liga, deporte, estado
- ✅ Búsqueda de eventos vivos
- ✅ Búsqueda de eventos próximos
- ✅ Búsqueda por rango de fechas
- ✅ Update de resultados
- ✅ Marcar como live

#### `entity_mapping_service.py`
- ✅ Create, link/update, deactivate
- ✅ Búsqueda: internal ID → external ID
- ✅ Búsqueda: external ID → internal ID
- ✅ Listar mapeos por entidad
- ✅ Listar mapeos por proveedor

#### `external_api.py`
- ✅ **TheOddsAPIClient**: Fetch sports, odds, event odds
- ✅ **APISpectsClient**: Fetch fixtures, teams, statistics
- ✅ Pool de clientes para manejo de recursos

### 2. **API REST Endpoints** (5 módulos de rutas)

#### `GET /v1/sports`
```
- List all sports (con filtro is_active)
- GET /v1/sports/{sport_id}
- GET /v1/sports/code/{code}
```

#### `POST/PUT/DELETE /v1/sports`
```
- POST: Create sport
- PUT /v1/sports/{sport_id}: Update
- DELETE /v1/sports/{sport_id}: Soft delete
```

#### `GET /v1/leagues`
```
- List leagues (filtros: sport_id, is_active)
- GET /v1/leagues/{league_id}
- GET /v1/leagues/code/{code}
```

#### `POST/PUT/DELETE /v1/leagues`
```
- POST: Create league
- PUT /v1/leagues/{league_id}: Update
- DELETE /v1/leagues/{league_id}: Soft delete
```

#### `GET /v1/competitors`
```
- List competitors (filtros: league_id, sport_id, is_active)
- GET /v1/competitors/{competitor_id}
```

#### `POST/PUT/DELETE /v1/competitors`
```
- POST: Create
- PUT /v1/competitors/{competitor_id}: Update
- DELETE /v1/competitors/{competitor_id}: Soft delete
```

#### `GET /v1/events`
```
- List events (filtros: league_id, sport_id, status, limit)
- GET /v1/events/{event_id}
- GET /v1/events/upcoming
- GET /v1/events/live
```

#### `POST/PUT/PATCH/DELETE /v1/events`
```
- POST: Create event
- PUT /v1/events/{event_id}: Update
- PATCH /v1/events/{event_id}/result: Update result & status
- PATCH /v1/events/{event_id}/mark-live: Mark as live
- DELETE /v1/events/{event_id}: Mark as cancelled
```

---

## 📊 Estructura de Código

### Servicios (Async-first)
```python
class SportService:
    async def create(sport_data: SportBase) → SportRead
    async def get_by_id(sport_id: int) → Optional[SportRead]
    async def get_by_code(code: str) → Optional[SportRead]
    async def list_all(is_active: Optional[bool]) → List[SportRead]
    async def update(sport_id: int, data) → Optional[SportRead]
    async def delete(sport_id: int) → bool
    async def commit()
```

### Rutas (Dependency Injection)
```python
@router.get("/sports")
async def list_sports(
    is_active: bool | None = None,
    session: AsyncSession = Depends(get_session)
):
    service = SportService(session)
    return await service.list_all(is_active=is_active)
```

### Clientes Externos
```python
# The Odds API
odds_api = TheOddsAPIClient(api_key)
sports = await odds_api.get_sports()
odds = await odds_api.get_odds(sport_key="soccer_epl")

# API-Sports
sports_api = APISpectsClient(api_key)
fixtures = await sports_api.get_fixtures(league_id=39, season=2024)
stats = await sports_api.get_statistics(fixture_id=1234)
```

---

## 🚀 Cómo Usar

### 1. **Levantar la API**
```bash
docker-compose up -d
```

### 2. **Crear un Sport**
```bash
curl -X POST http://localhost:8000/v1/sports \
  -H "Content-Type: application/json" \
  -d '{
    "code": "football",
    "name": "Football",
    "outcome_format": "1X2"
  }'
```

### 3. **Crear una Liga**
```bash
curl -X POST http://localhost:8000/v1/leagues \
  -H "Content-Type: application/json" \
  -d '{
    "sport_id": 1,
    "code": "epl",
    "name": "English Premier League",
    "country": "England"
  }'
```

### 4. **Crear Competidores (Equipos)**
```bash
curl -X POST http://localhost:8000/v1/competitors \
  -H "Content-Type: application/json" \
  -d '{
    "sport_id": 1,
    "league_id": "uuid-of-league",
    "name": "Manchester United",
    "country": "England"
  }'
```

### 5. **Crear un Evento (Partido)**
```bash
curl -X POST http://localhost:8000/v1/events \
  -H "Content-Type: application/json" \
  -d '{
    "league_id": "uuid-of-league",
    "sport_id": 1,
    "home_competitor_id": "uuid-home",
    "away_competitor_id": "uuid-away",
    "scheduled_start": "2024-12-01T15:00:00Z",
    "status": "scheduled"
  }'
```

### 6. **Obtener Eventos Próximos**
```bash
curl http://localhost:8000/v1/events/upcoming?limit=10
```

### 7. **Listar Eventos Vivos**
```bash
curl http://localhost:8000/v1/events/live
```

### 8. **Actualizar Resultado del Evento**
```bash
curl -X PATCH http://localhost:8000/v1/events/{event_id}/result \
  -H "Content-Type: application/json" \
  -d '{
    "final_result": {
      "home_score": 2,
      "away_score": 1,
      "home_outcome": "win"
    },
    "status_update": "completed"
  }'
```

---

## 🔗 Entity Mapping (Multi-Proveedor)

### Problema
```
The Odds API: team_id = 12345 (Man United)
API-Sports:   team_id = 33 (Man United)

¿Cómo evitar duplicados? → entity_mappings table
```

### Solución
```python
# Crear mapeo
await mapping_service.link_or_update(
    entity_type="competitor",
    internal_id=UUID("uuid-man-united"),
    provider_name="the_odds_api",
    external_id="12345",
    external_name="Manchester United"
)

# Mismo UUID, diferente proveedor
await mapping_service.link_or_update(
    entity_type="competitor",
    internal_id=UUID("uuid-man-united"),
    provider_name="api_sports",
    external_id="33",
    external_name="Manchester United"
)

# Búsqueda: external → internal
internal_id = await mapping_service.get_internal_id(
    entity_type="competitor",
    provider_name="the_odds_api",
    external_id="12345"
)
# → UUID("uuid-man-united")
```

---

## 📡 Clientes de APIs Externas

### The Odds API
```python
odds_api = TheOddsAPIClient(api_key)

# Obtener deportes disponibles
sports = await odds_api.get_sports()

# Obtener cuotas actuales
odds = await odds_api.get_odds(
    sport_key="soccer_epl",
    markets="h2h,spreads",
    region="eu"
)

# Obtener cuotas de evento específico
event_odds = await odds_api.get_event_odds(
    sport_key="soccer_epl",
    event_id="event-123"
)
```

### API-Sports
```python
sports_api = APISpectsClient(api_key)

# Obtener fixtures de una liga
fixtures = await sports_api.get_fixtures(
    league_id=39,  # Premier League
    season=2024
)

# Obtener estadísticas de un partido
stats = await sports_api.get_statistics(fixture_id=1234)
```

---

## 🔍 Próximos Pasos (Fase 3)

### Fase 3: Motores Predictivos & Backtesting
- [ ] Interfaz base `BaseSportModel`
- [ ] `PoissonFootballModel`
- [ ] `EloRatingModel`
- [ ] `TabularMLModel` (LightGBM)
- [ ] Probabilidad calibration
- [ ] De-vigging (multiplicativo + Shin)
- [ ] Kelly criterion calculator
- [ ] Endpoints: `/v1/predictions`, `/v1/backtest/runs`

---

**Estado**: FASE 2 ✅ COMPLETADA | Siguiente: FASE 3 🚀
