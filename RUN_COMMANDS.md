# D-MRSCE - Run Commands & Logs

## 🚀 How to Run the Project

### Start the Project (First Time or After Restart)
```powershell
cd "D:\FYP\Project Code\DMRSCE-main"
.\run_project.ps1
```

**This will:**
- Stop any existing containers
- Start all services using existing images (no rebuild)
- Use bind mounts so code changes reflect immediately

**Wait for:** 
```
Project is running!
Frontend: http://localhost:3000
Backend:  http://localhost:8000
```

**Rebuild only when dependencies or Dockerfiles change:**
```powershell
docker-compose build
docker-compose up -d
```

---

## 📋 View Logs

### View All Logs (Real-time)
```powershell
docker-compose logs -f
```
Press `Ctrl+C` to stop viewing logs

### View Backend Logs Only
```powershell
# Last 50 lines
docker logs dmrsce-main-backend-1 --tail 50

# Real-time (follow)
docker logs dmrsce-main-backend-1 --follow

# Last 100 lines and follow
docker logs dmrsce-main-backend-1 --tail 100 --follow
```

### View Frontend Logs
```powershell
# Last 50 lines
docker logs dmrsce-main-frontend-1 --tail 50

# Real-time
docker logs dmrsce-main-frontend-1 --follow
```

### View Database Logs
```powershell
docker logs dmrsce-main-db-1 --tail 50
```

### View Qdrant Vector DB Logs
```powershell
docker logs dmrsce-main-qdrant-1 --tail 50
```

---

## 🔄 Stop, Start, Restart Commands

### Stop All Services
```powershell
cd "D:\FYP\Project Code\DMRSCE-main"
docker-compose down
```

### Start Services (After Stopping)
```powershell
cd "D:\FYP\Project Code\DMRSCE-main"
docker-compose up -d
```

### Restart All Services
```powershell
docker-compose restart
```

### Restart Single Service
```powershell
# Restart backend only
docker-compose restart backend

# Restart frontend only
docker-compose restart frontend

# Restart database
docker-compose restart db
```

---

## 🔍 Check Service Status

### View Running Containers
```powershell
docker ps
```

**Expected output:** 4 containers running
- `dmrsce-main-frontend-1`
- `dmrsce-main-backend-1`
- `dmrsce-main-db-1`
- `dmrsce-main-qdrant-1`

### Detailed Container Status
```powershell
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
```

### Check Container Health
```powershell
docker ps -a
```

---

## 🧪 Test if Services are Working

### Test Frontend
```powershell
# Open in browser
Start-Process "http://localhost:3000"

# Or test with curl
Invoke-WebRequest http://localhost:3000 -UseBasicParsing
```

### Test Backend API
```powershell
# Open API documentation
Start-Process "http://localhost:8000/docs"

# Or test endpoint
Invoke-WebRequest http://localhost:8000/api/speech/speakers -UseBasicParsing
```

---

## 📊 Monitor Logs While Running

### Option 1: Separate Terminal Windows

**Terminal 1 - Backend Logs:**
```powershell
cd "D:\FYP\Project Code\DMRSCE-main"
docker logs dmrsce-main-backend-1 --follow
```

**Terminal 2 - Frontend Logs:**
```powershell
cd "D:\FYP\Project Code\DMRSCE-main"
docker logs dmrsce-main-frontend-1 --follow
```

### Option 2: All Logs Together
```powershell
cd "D:\FYP\Project Code\DMRSCE-main"
docker-compose logs -f
```

---

## 🐛 Troubleshooting Commands

### Container Not Running?
```powershell
# View all containers (including stopped)
docker ps -a

# Start specific container
docker start dmrsce-main-backend-1
docker start dmrsce-main-frontend-1
```

### Backend Errors?
```powershell
# See last 100 lines of backend logs
docker logs dmrsce-main-backend-1 --tail 100

# Search for errors
docker logs dmrsce-main-backend-1 --tail 200 | Select-String "error" -CaseSensitive:$false
```

### Clean Restart
```powershell
# Stop everything
docker-compose down

# Clean up
docker system prune -f

# Rebuild images (only if needed)
docker-compose build

# Start
.\run_project.ps1
```

---

## 📦 Model Verification Commands

### Check Models are Loaded
```powershell
# List all models
docker exec dmrsce-main-backend-1 ls -lh /models/

# Check Llama model
docker exec dmrsce-main-backend-1 ls -lh /models/llama3/

# Check embeddings
docker exec dmrsce-main-backend-1 ls -lh /models/embeddings/paraphrase-multilingual-MiniLM-L12-v2/

# Check Whisper
docker exec dmrsce-main-backend-1 ls -lh /models/whisper/
```

### Run Model Test Script
```powershell
docker exec dmrsce-main-backend-1 python /app/test_models.py
```

---

## 🎯 Quick Reference

### Daily Use Commands
```powershell
# Start project
cd "D:\FYP\Project Code\DMRSCE-main"
.\run_project.ps1

# View logs
docker logs dmrsce-main-backend-1 --follow

# Stop project
docker-compose down
```

### Most Useful Log Commands
```powershell
# Backend logs (real-time)
docker logs dmrsce-main-backend-1 --follow

# All services logs
docker-compose logs -f

# Last 50 lines of backend
docker logs dmrsce-main-backend-1 --tail 50

# Check what's running
docker ps
```

---

## 💡 Pro Tips

### 1. Monitor Backend in Separate Window
```powershell
# Open new terminal and run:
cd "D:\FYP\Project Code\DMRSCE-main"
docker logs dmrsce-main-backend-1 --follow --tail 50
```

### 2. Save Logs to File
```powershell
# Save backend logs
docker logs dmrsce-main-backend-1 > backend_logs.txt

# Save all logs
docker-compose logs > all_logs.txt
```

### 3. Filter Logs for Errors
```powershell
docker logs dmrsce-main-backend-1 --tail 200 | Select-String "ERROR|WARN|Error|Warning"
```

### 4. Check Resource Usage
```powershell
docker stats
```
Press `Ctrl+C` to exit

---

## 🔄 Complete Workflow

### Development Workflow
```powershell
# 1. Navigate to project
cd "D:\FYP\Project Code\DMRSCE-main"

# 2. Start services
.\run_project.ps1

# 3. Open logs in separate terminal
docker logs dmrsce-main-backend-1 --follow

# 4. Open application
Start-Process "http://localhost:3000"

# 5. When done, stop services
docker-compose down
```

### Fresh Start (If Issues)
```powershell
# 1. Stop and remove containers
docker-compose down

# 2. Clean Docker
docker system prune -f

# 3. Rebuild images
docker-compose build

# 4. Start services
.\run_project.ps1

# 5. Watch logs for errors
docker-compose logs -f
```

---

## ✅ Verify Everything is Running

Run this command to see all services:
```powershell
docker ps --format "table {{.Names}}\t{{.Status}}"
```

**Expected output:**
```
NAMES                      STATUS
dmrsce-main-frontend-1     Up X minutes
dmrsce-main-backend-1      Up X minutes
dmrsce-main-db-1           Up X minutes
dmrsce-main-qdrant-1       Up X minutes
```

**If all 4 are "Up", you're good to go!** ✅

---

## 🚨 Common Issues & Solutions

### "Container port is already allocated"
```powershell
# Stop any conflicting services
docker-compose down

# Or restart Docker Desktop
```

### "Backend keeps restarting"
```powershell
# Check logs for the error
docker logs dmrsce-main-backend-1 --tail 100

# Usually means a model failed to load
# Restart with:
.\run_project.ps1
```

### "Frontend shows loading forever"
```powershell
# Check if backend is running
docker ps | grep backend

# Check backend logs
docker logs dmrsce-main-backend-1 --tail 50

# Restart backend
docker-compose restart backend
```
