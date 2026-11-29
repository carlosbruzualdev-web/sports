# 🚀 Render Deployment Guide

## Prerequisitos
- Cuenta en [Render.com](https://render.com) (gratis)
- GitHub conectado a Render
- Variables de entorno configuradas

## ✅ Deploy Automático

### Opción 1: CLI (Recomendado)
```bash
# Instalar Render CLI
npm install -g @render/cli

# Login
render login

# Deploy todo
render deploy --blueprint-path render.yaml
```

### Opción 2: Dashboard Manual
1. Ir a https://render.com/dashboard
2. Click "New" → "Blueprint"
3. Seleccionar repositorio GitHub
4. Cargar `render.yaml`
5. Click "Deploy"

---

## 📊 Servicios que se crean automáticamente

| Servicio | Tipo | Plan | Puerto |
|----------|------|------|--------|
| sbp-postgres | PostgreSQL | Free | 5432 |
| sbp-redis | Redis | Free | 6379 |
| sbp-api | Web Service | Free | 8000 |
| sbp-worker | Background Worker | Free | - |
| sbp-beat | Background Worker | Free | - |

---

## 🔐 Variables de Entorno Requeridas

Crear en Render Dashboard para cada servicio:

```env
ODDS_API_KEY=tu_key_aqui
SPORTS_API_KEY=tu_key_aqui
KALSHI_API_KEY=tu_key_aqui
POLYMARKET_API_KEY=tu_key_aqui
SMTP_USERNAME=tu_email@gmail.com
SMTP_PASSWORD=tu_app_password
SMTP_FROM=alerts@sportsbetting.com
```

---

## 📡 URLs de Producción

Después del deploy:
- **Dashboard**: `https://sbp-frontend.onrender.com` (si agregas frontend)
- **API**: `https://sbp-api.onrender.com`
- **API Docs**: `https://sbp-api.onrender.com/docs`
- **Health**: `https://sbp-api.onrender.com/health`

---

## 🔄 Deploy Continuo

El archivo `render.yaml` está configurado con `autoDeploy: true`:
- Cada push a `main` hace deploy automático
- Ver logs en Render Dashboard

```bash
# Para hacer deploy
git push origin main
```

---

## 💰 Costo

- **Free Tier**: $0/mes (servicios hibernan después de 15 min inactividad)
- **Pro Tier**: $7/mes por servicio (siempre activo)

---

## 🆘 Troubleshooting

### API no conecta con DB
```
1. Verificar DATABASE_URL en env vars
2. Ver logs: Render Dashboard → Logs
3. Reiniciar servicio
```

### Workers no procesan tasks
```
1. Verificar TASK_QUEUE_BROKER
2. Verificar que Redis está running
3. Ver logs del worker
```

### Free tier demasiado lento
```
Upgrade a Pro: $7/mes por servicio
O usar Railway.app/Fly.io
```

---

## 📝 Próximos Pasos

1. ✅ Configurar variables de entorno en Render
2. ✅ Agregar dominio personalizado (opcional)
3. ✅ Configurar backups automáticos (Pro)
4. ✅ Monitorear logs en Dashboard

---

**¡Listo! Tu plataforma está en la nube 🌐**
