# D-MRSCE Quick Start Guide

## ✅ Your System Status

**All systems are operational!** D-MRSCE project is fully functional with all models loaded.

### Running Services
- ✅ Frontend: http://localhost:3000
- ✅ Backend API: http://localhost:8000
- ✅ API Documentation: http://localhost:8000/docs
- ✅ PostgreSQL Database: localhost:5432
- ✅ Qdrant Vector DB: localhost:6333

### Loaded Models
- ✅ **Llama-3.1-8B** (4.6 GB) - Summarization & Q&A
- ✅ **Sentence-Transformers** (298 MB) - Embeddings for PDF processing
- ✅ **Whisper Tiny** (73 MB) - Speech transcription
- ✅ **gTTS** - Text-to-Speech

---

## 🚀 How to Use Your Application

### 1. Access the Frontend
Open your web browser and go to:
```
http://localhost:3000
```

### 2. Upload and Process a PDF

**Steps:**
1. Click "Upload PDF" or drag-and-drop a PDF file
2. Wait for processing (creates embeddings for semantic search)
3. Once processed, you can:
   - Generate summaries (short/medium/detailed)
   - Ask questions about the PDF
   - Search within the document

**Expected Time:**
- Upload: Instant
- Processing: ~2-5 seconds per page
- Summary generation: ~15-30 seconds (medium)

### 3. Generate PDF Summaries

**Available Summary Types:**
- **Short**: ~100-150 words, 5-10 seconds
- **Medium**: ~400-550 words, 15-30 seconds ⭐ Recommended
- **Detailed**: ~800-1000 words, 30-60 seconds

**Tips for best results:**
- Use "medium" for most documents
- Use "detailed" for technical papers or research
- Use "short" for quick overviews

### 4. Ask Questions About PDFs

**How it works:**
1. Upload and process a PDF
2. Type your question in natural language
3. AI will search the PDF and provide answers with citations

**Example questions:**
- "What are the main findings of this research?"
- "Summarize the methodology section"
- "What conclusions does the author draw?"
- "Explain the key concepts in simple terms"

### 5. Summarize YouTube Videos

**Steps:**
1. Copy a YouTube video URL
2. Paste it into the app
3. System will:
   - Download and transcribe audio (Whisper)
   - Generate summary (Llama-3)
   - Extract key points

**Note:** First video may take longer as Whisper model loads

### 6. Use Speech-to-Text

**Features:**
- Upload audio files (WAV, MP3, WebM)
- Real-time transcription
- Multiple language support

### 7. Text-to-Speech

**Features:**
- Convert any text to speech
- Multiple language support
- Uses Google TTS (gTTS)

---

## 🔧 Management Commands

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

---

## 🐛 Troubleshooting

### Frontend Won't Load
```powershell
# Check if frontend is running
docker ps | grep frontend

# Restart frontend
docker-compose restart frontend

# Check logs
docker logs dmrsce-main-frontend-1 --tail 50
```

### Backend Not Responding
```powershell
# Check backend logs for errors
docker logs dmrsce-main-backend-1 --tail 100

# Restart backend
docker-compose restart backend

# Verify backend is accessible
curl http://localhost:8000/docs
```

### PDF Upload Fails
**Common causes:**
1. File too large (check backend logs)
2. Embeddings model loading (first upload takes longer)
3. Qdrant not responding

**Solution:**
```powershell
# Check Qdrant status
docker ps | grep qdrant

# Restart Qdrant
docker-compose restart qdrant

# Check backend logs
docker logs dmrsce-main-backend-1 --tail 50
```

### Summarization is Slow
**This is normal in CPU mode!**
- Expected time: 15-30 seconds for medium summaries
- Running on CPU (no GPU acceleration)

**To speed up (if you have NVIDIA GPU):**
1. Edit backend `.env` file
2. Set `LLAMA_N_GPU_LAYERS=35`
3. Restart backend: `docker-compose restart backend`

---

## 📊 Performance Optimization

### Current Configuration
- **Mode**: CPU only
- **Context Window**: 2048 tokens
- **CPU Threads**: 6
- **Whisper Model**: Tiny (fastest, lower accuracy)

### Upgrade Whisper for Better Accuracy
```powershell
# Download better model inside container
docker exec -it dmrsce-main-backend-1 bash

# Inside container:
python -c "import whisper; whisper.load_model('base', download_root='/models/whisper')"

# Exit and restart
exit
docker-compose restart backend
```

**Model Options:**
- `tiny` (73MB) - Currently using ☑️
- `base` (140MB) - Better accuracy, still fast
- `small` (460MB) - High accuracy
- `medium` (1.5GB) - Very high accuracy

---

## 🎯 API Testing (Optional)

### Test Backend Health
```powershell
# View API documentation
Start-Process "http://localhost:8000/docs"

# Test simple endpoint
Invoke-WebRequest http://localhost:8000/api/speech/speakers
```

### Example API Calls

#### Get TTS Speakers
```powershell
$response = Invoke-WebRequest -Uri "http://localhost:8000/api/speech/speakers" -Method GET
$response.Content | ConvertFrom-Json
```

#### Upload PDF (via API)
```powershell
$pdfPath = "C:\path\to\your\file.pdf"
$form = @{
    file = Get-Item -Path $pdfPath
}
Invoke-WebRequest -Uri "http://localhost:8000/api/pdf/upload" -Method POST -Form $form
```

---

## 📈 Expected Performance

Based on your CPU-only configuration:

| Operation | Expected Time |
|-----------|--------------|
| PDF Upload (10 pages) | 5-15 seconds |
| Short Summary | 5-10 seconds |
| Medium Summary | 15-30 seconds ⏱️ |
| Detailed Summary | 30-60 seconds |
| Q&A Response | 5-15 seconds |
| Speech Transcription (1 min) | 3-8 seconds |
| TTS (1 paragraph) | 1-3 seconds |

---

## ✅ Quick Health Check

Run this to verify everything is working:

```powershell
# Check all containers
docker ps

# Expected output: 4 containers running
# - dmrsce-main-frontend-1
# - dmrsce-main-backend-1
# - dmrsce-main-db-1
# - dmrsce-main-qdrant-1

# Test frontend
Start-Process "http://localhost:3000"

# Test backend API docs
Start-Process "http://localhost:8000/docs"
```

---

## 🎉 You're Ready!

Your D-MRSCE system is fully operational. All features are working:

✅ PDF Processing & Q&A  
✅ Document Summarization  
✅ YouTube Video Summarization  
✅ Speech Transcription  
✅ Text-to-Speech  
✅ Semantic Search  

**Start using your application at http://localhost:3000** 🚀

---

## 📚 Additional Resources

- **API Documentation**: http://localhost:8000/docs
- **Model Verification Report**: See `final_verification.md`
- **Troubleshooting Guide**: See `model_status_report.md`

For issues, check the backend logs:
```powershell
docker logs dmrsce-main-backend-1 --follow
```
