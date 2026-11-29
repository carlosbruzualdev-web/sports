# ⚡ QUICKSTART - INICIA TODO EN 5 MINUTOS

## 🎯 Prerequisitos

- **Docker Desktop** instalado: https://www.docker.com/products/docker-desktop
- **Node.js 18+** instalado: https://nodejs.org/
- **Git** instalado

Verifica:
```bash
docker --version
node --version
npm --version
```

---

## 🚀 OPCIÓN 1: Script Automático (Recomendado)

### **Windows (PowerShell)**
```powershell
cd C:\Users\Administrador\.copilot\chats\6c8c9081-00c1-41a0-9d5e-697c6c5987be\sports_betting_platform
.\start.ps1
```

### **Mac/Linux (Bash)**
```bash
cd ~/sports_betting_platform
chmod +x start.sh
./start.sh
```

El script hace TODO automáticamente ✅

---

## 🚀 OPCIÓN 2: Manual Step-by-Step

### **Terminal 1: Backend + Base de Datos**
```bash
cd sports_betting_platform

# Crear .env si no existe
cp .env.example .env

# Iniciar Docker
docker-compose up -d

# Esperar ~30 segundos y verificar
docker-compose ps
```

Deberías ver:
```
sbp_postgres    Running ✓
sbp_api         Running ✓
sbp_redis       Running ✓
sbp_worker      Running ✓
sbp_beat        Running ✓
```

### **Terminal 2: Frontend**
```bash
cd sports_betting_platform/frontend

npm install
npm run dev
```

Deberías ver:
```
✓ Ready in 2.5s
http://localhost:3000
```

### **Terminal 3: Monitoreo (Opcional)**
```bash
cd sports_betting_platform
docker-compose logs -f
```

---

## ✅ VERIFICACIÓN

Abre en tu navegador:

| URL | Esperado |
|-----|----------|
| http://localhost:3000 | Dashboard con métricas |
| http://localhost:8000/health | `{"status": "healthy"}` |
| http://localhost:8000/docs | Swagger API interactivo |

---

## 🎮 USO BÁSICO

### **Dashboard** (http://localhost:3000)
- Ver métricas principales
- Ver backtest runs recientes
- Acceso rápido a otras secciones

### **Predictions** (http://localhost:3000/predictions)
- Ingresa Event ID
- Ajusta Min EV
- Busca oportunidades EV+

### **Backtest** (http://localhost:3000/backtest)
- Crea nuevo backtest
- Selecciona modelo
- Ve resultados históricos

---

## 🔧 TROUBLESHOOTING

### Docker no inicia
```bash
# Reiniciar Docker Desktop
# Luego:
docker-compose up -d
```

### Puerto 8000 ya en uso
```bash
# Cambiar puerto en docker-compose.yml
# Línea ~49: "8000:8000" → "8001:8000"
docker-compose restart api
```

### Frontend no conecta con API
```bash
# Verificar que .env.local existe
cd frontend
cp .env.example .env.local

# Verificar NEXT_PUBLIC_API_URL
cat .env.local
# Debe tener: NEXT_PUBLIC_API_URL=http://localhost:8000

npm run dev
```

### Ver logs de error
```bash
docker-compose logs api          # API logs
docker-compose logs worker       # Worker logs
docker-compose logs postgres     # DB logs
```

---

## 📊 ARQUITECTURA CORRIENDO

```
Frontend (3000)
     ↓ HTTP
Backend (8000)
     ↓ SQL
PostgreSQL (5432)
     
Workers (Celery)
     ↓
Redis (6379)
```

---

## 🎯 Próximos Pasos

1. ✅ Iniciar sistema
2. 🔍 Explorar Dashboard
3. 📈 Crear primer backtest
4. 🔌 Agregar Kalshi (o tu casa de apuestas)

---

## 📱 Accesos Rápidos

```
Dashboard:  http://localhost:3000
API:        http://localhost:8000/v1
Docs:       http://localhost:8000/docs
Health:     http://localhost:8000/health
```

---

## ⏱️ Tiempo Total

- Script automático: **3-5 minutos**
- Manual: **5-10 minutos**

¡Listo! 🚀

---

## 🆘 Ayuda

Si algo falla:
1. Verifica Docker Desktop está corriendo
2. Verifica puertos disponibles (3000, 8000, 5432, 6379)
3. Revisa logs: `docker-compose logs`
4. Reinicia todo: `docker-compose down && docker-compose up -d`

---

**¿Necesitas ayuda?** Contacta al equipo de desarrollo.
