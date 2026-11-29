# ============================================
# D-MRSCE Project Runner
# Optimized for minimal disk usage and fast startup
# ============================================

param(
    [switch]$Build,     # Rebuild images (use when dependencies change)
    [switch]$Rebuild,   # Force full rebuild (use when Dockerfile changes)
    [switch]$Clean      # Clean up and rebuild everything
)

# ============================================
# Helper Functions
# ============================================

function Write-Header {
    param([string]$Message)
    Write-Host "============================================" -ForegroundColor Cyan
    Write-Host $Message -ForegroundColor Cyan
    Write-Host "============================================" -ForegroundColor Cyan
}

function Write-Info {
    param([string]$Message)
    Write-Host "[INFO] $Message" -ForegroundColor Green
}

function Write-Warning {
    param([string]$Message)
    Write-Host "[WARN] $Message" -ForegroundColor Yellow
}

# ============================================
# Main Execution
# ============================================

Write-Header "D-MRSCE Project Launcher"

# Stop existing containers
Write-Info "Stopping existing containers..."
docker-compose down

# Clean mode: Remove images and rebuild from scratch
if ($Clean) {
    Write-Warning "Clean mode: Removing images and volumes..."
    docker-compose down -v --rmi local
    Write-Info "Building images from scratch (this may take 30-40 minutes)..."
    docker-compose build --no-cache
}
# Rebuild mode: Full rebuild with Docker cache
elseif ($Rebuild) {
    Write-Info "Full rebuild mode (with cache)..."
    docker-compose build --pull
}
# Build mode: Rebuild only changed layers
elseif ($Build) {
    Write-Info "Rebuilding images (dependencies may have changed)..."
    docker-compose build
}
else {
    Write-Info "Using existing images (no rebuild)..."
    Write-Info "TIP: Use -Build flag if you changed requirements.txt or package.json"
}

# Start all services
Write-Info "Starting D-MRSCE services..."
docker-compose up -d

# Check if services started successfully
if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Header "D-MRSCE is Running!"
    Write-Host ""
    Write-Host "  Frontend:  " -NoNewline
    Write-Host "http://localhost:3000" -ForegroundColor Green
    Write-Host "  Backend:   " -NoNewline
    Write-Host "http://localhost:8000" -ForegroundColor Green
    Write-Host "  API Docs:  " -NoNewline
    Write-Host "http://localhost:8000/docs" -ForegroundColor Green
    Write-Host ""
    Write-Host "============================================" -ForegroundColor Cyan
    Write-Host ""
    Write-Info "Code changes will hot-reload automatically (no rebuild needed)"
    Write-Info "To rebuild: .\run_project.ps1 -Build"
    Write-Host ""
} else {
    Write-Host ""
    Write-Header "Failed to Start Services"
    Write-Host ""
    Write-Host "Check the logs with: docker-compose logs" -ForegroundColor Red
    Write-Host ""
}
