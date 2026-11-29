# DMRSCE Docker Image Import Script
# Purpose: Import Docker images from exported .tar file
# Author: FYP Project - DMRSCE
# Date: 2026-02-09

Write-Host "=== DMRSCE Docker Image Import ===" -ForegroundColor Cyan
Write-Host ""

# Define expected images
$expectedImages = @(
    "dmrsce-backend:latest",
    "dmrsce-frontend:latest",
    "postgres:15-alpine",
    "qdrant/qdrant:latest"
)

# Input file
$inputFile = "dmrsce_full_images.tar"

# Step 1: Verify Docker is running
Write-Host "[1/4] Verifying Docker is running..." -ForegroundColor Yellow
try {
    $dockerVersion = docker version --format '{{.Server.Version}}' 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw "Docker daemon is not running"
    }
    Write-Host "  OK Docker is running (version: $dockerVersion)" -ForegroundColor Green
} catch {
    Write-Host "  ERROR: Docker is not running or not installed" -ForegroundColor Red
    Write-Host "  Please start Docker Desktop and try again." -ForegroundColor Red
    exit 1
}

Write-Host ""

# Step 2: Verify input file exists
Write-Host "[2/4] Verifying input file exists..." -ForegroundColor Yellow
if (-not (Test-Path $inputFile)) {
    Write-Host "  ERROR: File not found: $inputFile" -ForegroundColor Red
    Write-Host "  Please ensure the .tar file is in the current directory." -ForegroundColor Red
    exit 1
}

$fileSize = (Get-Item $inputFile).Length / 1GB
Write-Host "  OK Found: $inputFile ($([math]::Round($fileSize, 2)) GB)" -ForegroundColor Green

Write-Host ""

# Step 3: Import images
Write-Host "[3/4] Importing images from $inputFile..." -ForegroundColor Yellow
Write-Host "  This may take several minutes..." -ForegroundColor Cyan

try {
    $output = docker load -i $inputFile 2>&1
    
    if ($LASTEXITCODE -ne 0) {
        throw "Docker load command failed: $output"
    }
    
    Write-Host "  OK Images loaded successfully!" -ForegroundColor Green
    
    # Display loaded images
    Write-Host ""
    Write-Host "  Loaded images:" -ForegroundColor Cyan
    $output -split "`n" | ForEach-Object {
        if ($_ -match "Loaded image") {
            Write-Host "    $_" -ForegroundColor Gray
        }
    }
} catch {
    Write-Host ""
    Write-Host "  ERROR: Failed to import images" -ForegroundColor Red
    Write-Host "  Details: $_" -ForegroundColor Red
    exit 1
}

Write-Host ""

# Step 4: Verify imported images
Write-Host "[4/4] Verifying imported images..." -ForegroundColor Yellow
$missingImages = @()

foreach ($image in $expectedImages) {
    $exists = docker images -q $image 2>$null
    if ($exists) {
        $size = docker images $image --format "{{.Size}}"
        Write-Host "  OK Verified: $image ($size)" -ForegroundColor Green
    } else {
        Write-Host "  ERROR Missing: $image" -ForegroundColor Red
        $missingImages += $image
    }
}

Write-Host ""

if ($missingImages.Count -gt 0) {
    Write-Host "  WARNING: Some expected images were not found!" -ForegroundColor Yellow
    Write-Host "  Missing images:" -ForegroundColor Yellow
    foreach ($img in $missingImages) {
        Write-Host "    - $img" -ForegroundColor Yellow
    }
    Write-Host ""
    Write-Host "  You may need to rebuild these images or check the export." -ForegroundColor Yellow
} else {
    Write-Host "  OK All expected images are available!" -ForegroundColor Green
}

Write-Host ""
Write-Host "=== Import Complete ===" -ForegroundColor Cyan
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "  1. Run 'docker-compose up -d' or 'run_project.ps1' to start the application" -ForegroundColor White
Write-Host "  2. Verify all services are running properly" -ForegroundColor White
Write-Host ""
