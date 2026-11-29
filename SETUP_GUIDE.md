# FYP-DMRSCE: Setup & Installation Guide

Complete step-by-step instructions for cloning and running the DM-RSCE project on a new machine.

---

## 📋 Prerequisites

Before you begin, ensure your system has the following installed:

| Software | Version | Download Link |
|----------|---------|---------------|
| **Git** | Latest | [git-scm.com](https://git-scm.com/downloads) |
| **Docker Desktop** | Latest | [docker.com](https://www.docker.com/products/docker-desktop/) |
| **Node.js** (Optional - for local dev) | 18+ | [nodejs.org](https://nodejs.org/) |
| **Python** (Optional - for local dev) | 3.10+ | [python.org](https://www.python.org/downloads/) |
| **PostgreSQL** (Optional - for local dev) | 15+ | [postgresql.org](https://www.postgresql.org/download/) |

> [!IMPORTANT]
> **Docker Desktop** is the recommended approach. It handles all dependencies automatically.

---

## 🚀 Option 1: Docker Setup (Recommended)

This is the easiest way to run the entire application stack.

### Step 1: Clone the Repository

```bash
git clone https://github.com/sayababbasi/FYP-DMRSCE.git
cd FYP-DMRSCE
```

### Step 2: Create Environment File

Create the environment configuration file from the template:

```bash
# On Windows (PowerShell)
Copy-Item .env.example .env

# On macOS/Linux
cp .env.example .env
```

### Step 3: Configure Environment Variables

Open the `.env` file and update with your credentials:

```env
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_secure_password
POSTGRES_DB=dmrsce_db
JWT_SECRET_KEY=generate_a_random_secret_key_here
```

### Step 4: Build and Start Containers

```bash
docker-compose up -d
```

> [!TIP]
> First-time build may take 10-20 minutes depending on your internet speed as it downloads ML models.
>
> If you update `requirements.txt`, `package.json`, or any Dockerfile, rebuild images:
> ```bash
> docker-compose build
> docker-compose up -d
> ```

### Step 5: Access the Application

Once all containers are running:

| Service | URL |
|---------|-----|
| **Frontend** | http://localhost:3000 |
| **Backend API** | http://localhost:8000 |
| **API Docs (Swagger)** | http://localhost:8000/docs |
| **Qdrant Dashboard** | http://localhost:6333/dashboard |

### Step 6: Stop the Application

```bash
# Press Ctrl+C to stop, or run:
docker-compose down

# To also remove volumes (database data):
docker-compose down -v
```

---

## 💻 Option 2: Local Development Setup

For development without Docker.

### Step 1: Clone and Setup

```bash
git clone https://github.com/sayababbasi/FYP-DMRSCE.git
cd FYP-DMRSCE
```

### Step 2: Database Setup

1. Install **PostgreSQL** and **Qdrant**
2. Create a database:

```sql
CREATE DATABASE dmrsce_db;
```

3. Start Qdrant (using Docker for simplicity):

```bash
docker run -p 6333:6333 -p 6334:6334 qdrant/qdrant:latest
```

### Step 3: Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
.\venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy and configure environment
cp .env.example .env
# Edit .env with your database credentials

# Run the backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Step 4: Frontend Setup

Open a **new terminal**:

```bash
cd frontend

# Install dependencies
npm install

# Copy and configure environment
cp .env.example .env.local
# Edit .env.local if needed

# Run the frontend
npm run dev
```

### Step 5: Access the Application

- Frontend: http://localhost:3000
- Backend: http://localhost:8000/docs

---

## 🔧 Troubleshooting

### Docker Build Fails

```bash
# Clean up and rebuild
docker-compose down -v
docker system prune -a
docker-compose build
docker-compose up -d
```

### Port Already in Use

```bash
# Find and kill process on port (Windows)
netstat -ano | findstr :3000
taskkill /PID <PID_NUMBER> /F

# On macOS/Linux
lsof -i :3000
kill -9 <PID>
```

### Database Connection Issues

- Ensure PostgreSQL service is running
- Verify credentials in `.env` file
- Check if port 5432 is accessible

---

## 📁 Project Structure

```
FYP-DMRSCE/
├── backend/           # FastAPI Python backend
│   ├── app/          # Application code
│   ├── scripts/      # Database & utility scripts
│   └── tests/        # Test files
├── frontend/          # Next.js React frontend
│   ├── app/          # Pages and routes
│   └── components/   # UI components
├── docs/              # Project documentation
├── deployment/        # Docker and deployment configs
├── docker-compose.yml # Docker orchestration
└── README.md          # Project overview
```

---

## ✅ Verification Checklist

After setup, verify everything works:

- [ ] Frontend loads at http://localhost:3000
- [ ] Can access API docs at http://localhost:8000/docs
- [ ] Can register a new user account
- [ ] Can login successfully
- [ ] Can upload a PDF document
- [ ] Can process a YouTube video URL
- [ ] Chat interface responds to queries

---

*Report generated on: January 31, 2026*
*Repository: https://github.com/sayababbasi/FYP-DMRSCE*
