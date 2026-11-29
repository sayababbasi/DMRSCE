# ==================================================
# D-MRSCE PROJECT DEMO SCRIPT
# Deep Multimodal Retrieval & Summarization Chat Engine
# ==================================================

<#
.SYNOPSIS
    Demo script to showcase D-MRSCE project functionality for FYP presentation

.DESCRIPTION
    This script demonstrates all key features of the D-MRSCE project:
    - Docker-based deployment
    - YouTube video summarization
    - PDF document analysis
    - Chat-based interaction with documents
    - Multimodal search and retrieval

.USAGE
    .\demo_project.ps1
#>

param(
    [switch]$SkipBrowser,  # Don't open browser automatically
    [switch]$Verbose       # Show detailed output
)

Write-Host "===================================================" -ForegroundColor Cyan
Write-Host "  D-MRSCE PROJECT DEMONSTRATION" -ForegroundColor Cyan
Write-Host "  Deep Multimodal Retrieval & Summarization Chat Engine" -ForegroundColor Cyan
Write-Host "===================================================" -ForegroundColor Cyan
Write-Host ""

# Function to print section headers
function Write-Section {
    param([string]$Title)
    Write-Host ""
    Write-Host "---------------------------------------------------" -ForegroundColor Yellow
    Write-Host "  $Title" -ForegroundColor Yellow
    Write-Host "---------------------------------------------------" -ForegroundColor Yellow
}

# Function to wait for user input
function Wait-Demo {
    param([string]$Message = "Press Enter to continue...")
    Write-Host ""
    Write-Host $Message -ForegroundColor Green
    Read-Host
}

# ===== STEP 1: Check Prerequisites =====
Write-Section "Step 1: Checking Prerequisites"

Write-Host "[*] Checking Docker..." -ForegroundColor Cyan
try {
    $dockerVersion = docker --version
    Write-Host "[✓] Docker is installed: $dockerVersion" -ForegroundColor Green
} catch {
    Write-Host "[✗] Docker is not installed or not in PATH" -ForegroundColor Red
    Write-Host "    Please install Docker Desktop from: https://www.docker.com/products/docker-desktop" -ForegroundColor Yellow
    exit 1
}

Write-Host "[*] Checking Docker Compose..." -ForegroundColor Cyan
try {
    $composeVersion = docker-compose --version
    Write-Host "[✓] Docker Compose is installed: $composeVersion" -ForegroundColor Green
} catch {
    Write-Host "[✗] Docker Compose is not installed" -ForegroundColor Red
    exit 1
}

Wait-Demo "Prerequisites check complete!`nPress Enter to start the project..."

# ===== STEP 2: Start the Project =====
Write-Section "Step 2: Starting D-MRSCE Services"

Write-Host "[*] Stopping any existing containers..." -ForegroundColor Cyan
docker-compose down 2>$null

Write-Host "[*] Starting all services (this may take a moment)..." -ForegroundColor Cyan
docker-compose up -d

if ($LASTEXITCODE -eq 0) {
    Write-Host "[✓] All services started successfully!" -ForegroundColor Green
} else {
    Write-Host "[✗] Failed to start services" -ForegroundColor Red
    Write-Host "    Run 'docker-compose logs' to see error details" -ForegroundColor Yellow
    exit 1
}

Write-Host ""
Write-Host "Waiting for services to initialize (15 seconds)..." -ForegroundColor Cyan
Start-Sleep -Seconds 15

# ===== STEP 3: Check Service Health =====
Write-Section "Step 3: Verifying Service Health"

Write-Host "[*] Checking Backend API..." -ForegroundColor Cyan
try {
    $response = Invoke-WebRequest -Uri "http://localhost:8000/docs" -UseBasicParsing -TimeoutSec 5
    if ($response.StatusCode -eq 200) {
        Write-Host "[✓] Backend API is running" -ForegroundColor Green
    }
} catch {
    Write-Host "[✗] Backend API is not responding" -ForegroundColor Red
    Write-Host "    This may take longer on first start (downloading ML models)" -ForegroundColor Yellow
}

Write-Host "[*] Checking Frontend..." -ForegroundColor Cyan
try {
    $response = Invoke-WebRequest -Uri "http://localhost:3000" -UseBasicParsing -TimeoutSec 5
    if ($response.StatusCode -eq 200) {
        Write-Host "[✓] Frontend is running" -ForegroundColor Green
    }
} catch {
    Write-Host "[✗] Frontend is not responding" -ForegroundColor Red
}

Write-Host "[*] Checking Database..." -ForegroundColor Cyan
$dbStatus = docker ps --filter "name=dmrsce-main-db-1" `
    --format "{{.Status}}"
if ($dbStatus -match "Up") {
    Write-Host "[✓] PostgreSQL database is running" -ForegroundColor Green
} else {
    Write-Host "[✗] Database is not running" -ForegroundColor Red
}

Write-Host "[*] Checking Vector Database (Qdrant)..." -ForegroundColor Cyan
$qdrantStatus = docker ps --filter "name=dmrsce-main-qdrant-1" `
    --format "{{.Status}}"
if ($qdrantStatus -match "Up") {
    Write-Host "[✓] Qdrant vector database is running" -ForegroundColor Green
} else {
    Write-Host "[✗] Qdrant is not running" -ForegroundColor Red
}

Wait-Demo "Health check complete!`nPress Enter to open the application..."

# ===== STEP 4: Open Application =====
Write-Section "Step 4: Opening Application"

if (-not $SkipBrowser) {
    Write-Host "[*] Opening frontend in browser..." -ForegroundColor Cyan
    Start-Process "http://localhost:3000"
    
    Start-Sleep -Seconds 2
    
    Write-Host "[*] Opening API documentation..." -ForegroundColor Cyan
    Start-Process "http://localhost:8000/docs"
}

Write-Host ""
Write-Host "===================================================" -ForegroundColor Cyan
Write-Host "  APPLICATION IS READY!" -ForegroundColor Cyan
Write-Host "===================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "  Frontend:     http://localhost:3000" -ForegroundColor Green
Write-Host "  Backend API:  http://localhost:8000" -ForegroundColor Green
Write-Host "  API Docs:     http://localhost:8000/docs" -ForegroundColor Green
Write-Host ""
Write-Host "===================================================" -ForegroundColor Cyan

# ===== STEP 5: Demo Instructions =====
Write-Section "Step 5: Feature Dem onstration"

Write-Host ""
Write-Host "KEY FEATURES TO DEMONSTRATE:" -ForegroundColor Yellow
Write-Host ""

Write-Host "1. YOUTUBE VIDEO SUMMARIZATION" -ForegroundColor Cyan
Write-Host "   - Navigate to YouTube Summarization section"
Write-Host "   - Paste a YouTube URL (e.g., educational video, lecture)"
Write-Host "   - Wait for transcription and summarization"
Write-Host "   - Show: transcript, summary, key points"
Write-Host ""

Write-Host "2. PDF DOCUMENT ANALYSIS" -ForegroundColor Cyan
Write-Host "   - Navigate to PDF Upload section"
Write-Host "   - Upload a PDF document (research paper, report)"
Write-Host "   - Show: text extraction, semantic search, chat interface"
Write-Host "   - Ask questions about the document content"
Write-Host ""

Write-Host "3. MULTIMODAL SEARCH" -ForegroundColor Cyan
Write-Host "   - Use the search interface"
Write-Host "   - Search across multiple documents" 
Write-Host "   - Show: semantic similarity, relevant results"
Write-Host ""

Write-Host "4. CHAT INTERFACE" -ForegroundColor Cyan
Write-Host "   - Chat with your uploaded documents"
Write-Host "   - Ask specific questions"
Write-Host "   - Show: context-aware responses, source citations"
Write-Host ""

Write-Host "SAMPLE DEMO FLOW:" -ForegroundColor Yellow
Write-Host "  ① Upload a research paper (PDF)" 
Write-Host "  ② Summarize an educational YouTube video"
Write-Host "  ③ Ask questions about both sources"
Write-Host "  ④ Demonstrate cross-document search"
Write-Host ""

Wait-Demo "Ready to present!`nPress Enter when demo is complete..."

# ===== STEP 6: Cleanup Options =====
Write-Section "Step 6: Cleanup Options"

Write-Host ""
Write-Host "Choose an option:" -ForegroundColor Yellow
Write-Host "  1. Keep services running (recommended for continued demo)"
Write-Host "  2. Stop services (keep data)"
Write-Host "  3. Stop and remove all data (full cleanup)"
Write-Host ""

$choice = Read-Host "Enter choice (1-3)"

switch ($choice) {
    "1" {
        Write-Host "[*] Services will continue running" -ForegroundColor Green
        Write-Host "    To stop later, run: docker-compose down" -ForegroundColor Cyan
    }
    "2" {
        Write-Host "[*] Stopping services..." -ForegroundColor Cyan
        docker-compose down
        Write-Host "[✓] Services stopped, data preserved" -ForegroundColor Green
    }
    "3" {
        Write-Host "[*] Stopping services and removing data..." -ForegroundColor Cyan
        docker-compose down -v
        Write-Host "[✓] Complete cleanup done" -ForegroundColor Green
    }
    default {
        Write-Host "[*] Keeping services running (default)" -ForegroundColor Green
    }
}

Write-Host ""
Write-Host "===================================================" -ForegroundColor Cyan
Write-Host "  DEMO COMPLETE!" -ForegroundColor Cyan
Write-Host "  Thank you for using D-MRSCE" -ForegroundColor Cyan
Write-Host "===================================================" -ForegroundColor Cyan
Write-Host ""
