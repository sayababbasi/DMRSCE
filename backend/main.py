from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
env_path = Path(__file__).parent.parent / "env" / "local.env"
if env_path.exists():
    load_dotenv(dotenv_path=env_path)
    print(f"Loaded environment variables from: {env_path}")
else:
    print(f"Warning: {env_path} not found. Using default environment variables.")

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import auth, yt_qa
from app.core.config import get_settings
from app.core.utils import get_logger

settings = get_settings()
logger = get_logger()

app = FastAPI(title=settings.app_name)

# CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(yt_qa.router)

@app.get("/health")
async def healthcheck():
    logger.info("Healthcheck ping")
    return {"status": "ok"}

