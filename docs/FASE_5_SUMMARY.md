# FASE 5 - WORKERS & AUTOMATION - RESUMEN RÁPIDO

## ✅ Completado

### 1. **Celery App** (`app/celery_app.py`)
```
Broker: Redis
Backend: Redis
Queues: default, odds, predictions, alerts
Time Limit: 30 min (hard), 25 min (soft)
```

### 2. **Tasks** (`app/tasks.py`)

#### Tareas Implementadas:
- **fetch_all_odds** (cada 5 min)
  - Obtiene cuotas de The Odds API
  - Almacena en BD
  
- **generate_predictions** (cada 1 hora)
  - Genera predicciones para eventos próximos
  - Ejecuta modelos
  
- **send_ev_alerts** (cada 10 min)
  - Busca oportunidades EV+
  - Envía alertas por email
  
- **send_backtest_notification** (on-demand)
  - Notifica cuando backtest completa

### 3. **Docker Compose Actualizado**

Ahora incluye:
- ✅ **Redis** (broker + backend)
- ✅ **Worker** (Celery worker - 4 concurrencia)
- ✅ **Celery Beat** (scheduler)

```bash
# Iniciar todo
docker-compose up -d

# Ver logs
docker-compose logs -f worker
docker-compose logs -f celery-beat
docker-compose logs -f redis
```

### 4. **Updated Requirements**
Agregadas dependencias:
- celery==5.3.4
- redis==5.0.1

---

## 📊 Arquitectura Workers

```
API (8000)
   ↓
Celery Task
   ↓
Redis (6379) ← Broker
   ↓
Worker (4 concurrency)
   ↓
PostgreSQL (5432)
```

---

## 🚀 Cómo ejecutar FASE 5

### Opción 1: Docker (Recomendado)
```bash
cd sports_betting_platform

# Instalar dependencias nuevas
pip install celery redis

# Iniciar stack completo
docker-compose up -d

# Ver estado
docker-compose ps
docker-compose logs -f
```

### Opción 2: Local (Development)
```bash
# Terminal 1: API
cd backend
python -m uvicorn app.main:app --reload

# Terminal 2: Redis
redis-server

# Terminal 3: Worker
celery -A app.celery_app worker -l info

# Terminal 4: Celery Beat
celery -A app.celery_app beat -l info
```

---

## 📈 Schedule de Tareas

| Tarea | Intervalo | Queue |
|-------|-----------|-------|
| fetch_all_odds | 5 min | odds |
| generate_predictions | 1 hora | predictions |
| send_ev_alerts | 10 min | alerts |

---

## 🔧 Configuración en .env

```env
TASK_QUEUE_BROKER=redis://redis:6379/0
WORKER_CONCURRENCY=4
ODDS_FETCH_INTERVAL_MINUTES=5
```

---

## 📝 Próximas mejoras (Fase 6+)

- [ ] Email alerts integradas (SMTP)
- [ ] WebSocket para updates en vivo
- [ ] Monitoring de workers (Flower)
- [ ] Dead letter queue para fallos
- [ ] Retry logic con exponential backoff
- [ ] Task rate limiting
- [ ] Performance metrics

---

**Estado**: FASE 5 ✅ COMPLETADA | Stack Completo Implementado 🎉
