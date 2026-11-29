<#
.SYNOPSIS
Deploys local DMRSCE changes to the live Ubuntu server automatically.

.DESCRIPTION
This script archives the backend and frontend folders, ignoring large directories like
node_modules, .venv, and models. It then uploads the archive via SCP to the live server,
extracts it, rebuilds the Next.js frontend, and restarts both background services.
#>

$ServerIP = "129.213.18.173"
$ServerUser = "ubuntu"
$SshKey = "C:\ssh\ssh-key-2026-06-22.key"
$ArchivePath = "project_update.tar.gz"

Write-Host "==============================================" -ForegroundColor Cyan
Write-Host "🚀 DMRSCE Easy Push - Live Server Deployment" -ForegroundColor Cyan
Write-Host "==============================================" -ForegroundColor Cyan

# Step 1: Create Archive
Write-Host "`n[1/3] Archiving local changes..." -ForegroundColor Yellow
# We use tar to compress backend and frontend, excluding heavy folders
tar --exclude="node_modules" --exclude=".venv" --exclude=".git" --exclude="models" --exclude="__pycache__" --exclude=".next" -czf $ArchivePath backend frontend

if (-not (Test-Path $ArchivePath)) {
    Write-Host "❌ Failed to create archive." -ForegroundColor Red
    exit 1
}

# Step 2: Upload to Server
Write-Host "`n[2/3] Uploading changes to live server ($ServerIP)..." -ForegroundColor Yellow
scp -i $SshKey $ArchivePath ${ServerUser}@${ServerIP}:/home/${ServerUser}/

if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Upload failed. Please check your SSH connection." -ForegroundColor Red
    Remove-Item $ArchivePath
    exit 1
}

# Step 3: Extract and Restart Services
Write-Host "`n[3/3] Building and Restarting services on live server..." -ForegroundColor Yellow
$RemoteCommand = @"
    cd /home/ubuntu &&
    echo 'Extracting new files...' &&
    tar -xzf $ArchivePath -C DMRSCE/ &&
    rm $ArchivePath &&
    echo 'Rebuilding frontend...' &&
    cd DMRSCE/frontend &&
    npm install --legacy-peer-deps &&
    npm run build &&
    echo 'Restarting background services...' &&
    sudo systemctl restart dmrsce-frontend &&
    sudo systemctl restart dmrsce-backend &&
    echo 'Done!'
"@

ssh -i $SshKey ${ServerUser}@${ServerIP} $RemoteCommand

if ($LASTEXITCODE -eq 0) {
    Write-Host "`n✅ Deployment Successful! The live server is running your latest code." -ForegroundColor Green
} else {
    Write-Host "`n⚠️ Deployment completed with some errors. Please check the logs above." -ForegroundColor Yellow
}

# Cleanup local archive
Remove-Item $ArchivePath
