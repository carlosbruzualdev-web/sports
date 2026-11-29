# Script para iniciar TODA la plataforma en Windows
# Uso: .\start.ps1

Write-Host "=================================================="
Write-Host "Starting Sports Betting Platform" -ForegroundColor Green
Write-Host "=================================================="
Write-Host ""

# Verificar Docker
Write-Host "Checking Docker..." -ForegroundColor Cyan
try {
    docker --version | Out-Null
    docker compose version | Out-Null
} catch {
    Write-Host "ERROR: Docker not installed" -ForegroundColor Red
    Write-Host "   Download: https://www.docker.com/products/docker-desktop"
    exit 1
}

Write-Host "Docker found" -ForegroundColor Green
Write-Host ""

# Verificar/crear .env
Write-Host "Setting up environment..." -ForegroundColor Cyan
if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "  Created .env (edit with your API keys)" -ForegroundColor Yellow
}

# Iniciar stack
Write-Host ""
Write-Host "=================================================="
Write-Host "Starting Docker services..." -ForegroundColor Cyan
Write-Host "=================================================="

docker-compose down 2>$null
docker-compose up -d

# Esperar a que PostgreSQL esté listo
Write-Host ""
Write-Host "Waiting for PostgreSQL to be ready..."
Start-Sleep -Seconds 10

# Verificar servicios
Write-Host ""
Write-Host "=================================================="
Write-Host "Service Status:" -ForegroundColor Green
Write-Host "=================================================="
docker-compose ps

# Verificar API
Write-Host ""
Write-Host "Waiting for API to be ready..."
Start-Sleep -Seconds 5

try {
    $response = Invoke-WebRequest -Uri "http://localhost:8000/health" -UseBasicParsing
    if ($response.Content -like "*healthy*") {
        Write-Host "API Backend: http://localhost:8000" -ForegroundColor Green
        Write-Host "API Docs: http://localhost:8000/docs" -ForegroundColor Green
    }
} catch {
    Write-Host "API still starting (wait 10 more seconds)" -ForegroundColor Yellow
}

# Frontend
Write-Host ""
Write-Host "=================================================="
Write-Host "Starting Frontend..." -ForegroundColor Cyan
Write-Host "=================================================="

Set-Location frontend

if (-not (Test-Path "node_modules")) {
    Write-Host "Installing dependencies (first time)..."
    npm install --silent
}

if (-not (Test-Path ".env.local")) {
    Copy-Item ".env.example" ".env.local"
}

Write-Host ""
Write-Host "=================================================="
Write-Host "SUCCESS!" -ForegroundColor Green
Write-Host "=================================================="
Write-Host ""
Write-Host "Access points:"
Write-Host "   Dashboard:    http://localhost:3000"
Write-Host "   API Docs:     http://localhost:8000/docs"
Write-Host "   Health:       http://localhost:8000/health"
Write-Host ""
Write-Host "Services running:"
Write-Host "   PostgreSQL 16   (port 5432)"
Write-Host "   FastAPI        (port 8000)"
Write-Host "   Redis          (port 6379)"
Write-Host "   Celery Worker  (background)"
Write-Host "   Celery Beat    (scheduler)"
Write-Host ""
Write-Host "Next steps:"
Write-Host "   1. npm run dev      (en frontend/)"
Write-Host "   2. Open http://localhost:3000"
Write-Host "   3. Start using!"
Write-Host ""
Write-Host "Logs:"
Write-Host "   docker-compose logs -f api"
Write-Host "   docker-compose logs -f worker"
Write-Host ""
