#!/bin/bash
# Script para iniciar TODA la plataforma de apuestas deportivas
# Uso: bash start.sh

set -e

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

echo "=================================================="
echo "🚀 Iniciando Sports Betting Platform"
echo "=================================================="
echo ""

# Verificar Docker
echo "✓ Verificando Docker..."
if ! command -v docker &> /dev/null; then
    echo "❌ Docker no está instalado"
    echo "   Descarga: https://www.docker.com/products/docker-desktop"
    exit 1
fi

if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo "❌ Docker Compose no está instalado"
    exit 1
fi

echo "✓ Docker encontrado"
echo ""

# Verificar/crear .env
echo "✓ Configurando variables de entorno..."
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "  → Creado .env (edítalo con tus API keys)"
fi

# Iniciar stack
echo ""
echo "=================================================="
echo "📦 Iniciando servicios Docker..."
echo "=================================================="

docker-compose down 2>/dev/null || true
docker-compose up -d

# Esperar a que PostgreSQL esté listo
echo ""
echo "⏳ Esperando que PostgreSQL esté listo..."
sleep 10

# Verificar servicios
echo ""
echo "=================================================="
echo "✅ Estado de servicios:"
echo "=================================================="
docker-compose ps

# Verificar API health
echo ""
echo "⏳ Esperando que API esté lista..."
sleep 5

API_HEALTH=$(curl -s http://localhost:8000/health || echo "error")
if echo "$API_HEALTH" | grep -q "healthy"; then
    echo "✓ API Backend: http://localhost:8000 ✅"
    echo "✓ API Docs: http://localhost:8000/docs 📚"
else
    echo "⚠ API aún iniciando (espera 10 segundos más)"
fi

# Frontend
echo ""
echo "=================================================="
echo "🎨 Iniciando Frontend..."
echo "=================================================="
cd frontend

if [ ! -d "node_modules" ]; then
    echo "⏳ Instalando dependencias (primera vez)..."
    npm install --silent
fi

# Crear .env.local si no existe
if [ ! -f ".env.local" ]; then
    cp .env.example .env.local
fi

echo ""
echo "=================================================="
echo "🎉 TODO LISTO!"
echo "=================================================="
echo ""
echo "📊 Accesos:"
echo "   • Dashboard:     http://localhost:3000"
echo "   • API Docs:      http://localhost:8000/docs"
echo "   • Health Check:  http://localhost:8000/health"
echo ""
echo "🔄 Services corriendo:"
echo "   ✓ PostgreSQL 16   (puerto 5432)"
echo "   ✓ FastAPI        (puerto 8000)"
echo "   ✓ Redis          (puerto 6379)"
echo "   ✓ Celery Worker  (background)"
echo "   ✓ Celery Beat    (scheduler)"
echo ""
echo "📋 Próximos pasos:"
echo "   1. npm run dev      (en frontend/)"
echo "   2. Abre http://localhost:3000"
echo "   3. ¡Comienza a usar!"
echo ""
echo "Logs:"
echo "   docker-compose logs -f api"
echo "   docker-compose logs -f worker"
echo ""
