Testing Model Working:
 docker exec dmrsce-main-backend-1  python /app/test_models.py


# Start all services
.\run_project.ps1

# Check status
docker-compose ps

# View logs
docker-compose logs -f backend
docker-compose logs -f frontend

# Stop services
docker-compose down


 Summar ization Not Working:
# Check Llama model is loaded
docker exec dmrsce-main-backend-1 ls -lh /models/llama3/*.gguf
# Check backend logs
docker logs dmrsce-main-backend-1 --tail 50


 Management Commands

### Check Container Status
```powershell
docker ps
```

### View Backend Logs
```powershell
docker logs dmrsce-main-backend-1 --tail 50
```

### View Frontend Logs
```powershell
docker logs dmrsce-main-frontend-1 --tail 50
```

### Restart Services
```powershell
# Restart backend only
docker-compose restart backend

# Restart all services
docker-compose restart

# Stop all services
docker-compose down

# Start all services
docker-compose up -d
```

### Check Model Status
```powershell
# List all models
docker exec dmrsce-main-backend-1 ls -lh /models/

# Check Llama model
docker exec dmrsce-main-backend-1 ls -lh /models/llama3/

# Check embeddings model
docker exec dmrsce-main-backend-1 ls -lh /models/embeddings/paraphrase-multilingual-MiniLM-L12-v2/

# Check Whisper model
docker exec dmrsce-main-backend-1 ls -lh /models/whisper/
```