# DMRSCE Docker Image Export Script
# Purpose: Export all required Docker images for offline transfer
# Author: FYP Project - DMRSCE
# Date: 2026-02-09

Write-Host "=== DMRSCE Docker Image Export ===" -ForegroundColor Cyan
Write-Host ""

# Define required images
$images = @(
    "dmrsce-backend:latest",
    "dmrsce-frontend:latest",
    "postgres:15-alpine",
    "qdrant/qdrant:latest"
)

# Output file
$outputFile = "dmrsce_full_images.tar"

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

# Step 2: Check if all required images exist
Write-Host "[2/4] Checking if all required images exist..." -ForegroundColor Yellow
$missingImages = @()

foreach ($image in $images) {
    $exists = docker images -q $image 2>$null
    if ($exists) {
        Write-Host "  OK Found: $image" -ForegroundColor Green
    } else {
        Write-Host "  ERROR Missing: $image" -ForegroundColor Red
        $missingImages += $image
    }
}

if ($missingImages.Count -gt 0) {
    Write-Host ""
    Write-Host "  ERROR: Missing images detected!" -ForegroundColor Red
    Write-Host "  Please build/pull these images first:" -ForegroundColor Red
    foreach ($img in $missingImages) {
        Write-Host "    - $img" -ForegroundColor Red
    }
    exit 1
}

Write-Host ""

# Step 3: Calculate total size
Write-Host "[3/4] Calculating total export size..." -ForegroundColor Yellow
$totalSize = 0
foreach ($image in $images) {
    $size = docker images $image --format "{{.Size}}"
    Write-Host "  - $image : $size" -ForegroundColor Cyan
}

Write-Host ""

# Step 4: Export images
Write-Host "[4/4] Exporting images to $outputFile..." -ForegroundColor Yellow
Write-Host "  This may take several minutes depending on image sizes..." -ForegroundColor Cyan

try {
    # Use PowerShell array expansion for proper argument passing
    docker save -o $outputFile $images
    
    if ($LASTEXITCODE -ne 0) {
        throw "Docker save command failed"
    }
    
    # Verify the output file was created
    if (Test-Path $outputFile) {
        $fileSize = (Get-Item $outputFile).Length / 1GB
        Write-Host ""
        Write-Host "  SUCCESS: Images exported successfully!" -ForegroundColor Green
        Write-Host "  File: $outputFile" -ForegroundColor Green
        Write-Host "  Size: $([math]::Round($fileSize, 2)) GB" -ForegroundColor Green
    } else {
        throw "Output file was not created"
    }
} catch {
    Write-Host ""
    Write-Host "  ERROR: Failed to export images" -ForegroundColor Red
    Write-Host "  Details: $_" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "=== Export Complete ===" -ForegroundColor Cyan
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "  1. Transfer '$outputFile' to the target PC" -ForegroundColor White
Write-Host "  2. Run 'import_images.ps1' on the target PC" -ForegroundColor White
Write-Host ""
