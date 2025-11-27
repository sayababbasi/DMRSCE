from pathlib import Path
from dotenv import load_dotenv

env_path = Path(__file__).parent.parent / "env" / "local.env"
if env_path.exists():
    encodings = ['utf-8', 'utf-8-sig', 'utf-16', 'utf-16-le', 'utf-16-be', 'latin-1']
    loaded = False
    for encoding in encodings:
        try:
            with open(env_path, 'r', encoding=encoding) as f:
                load_dotenv(stream=f, override=True)
            print(f"Loaded environment variables from: {env_path} (encoding: {encoding})")
            loaded = True
            break
        except (UnicodeDecodeError, UnicodeError, OSError):
            continue
    
    if not loaded:
        print(f"Warning: Could not load {env_path} with any encoding. Using default environment variables.")
else:
    print(f"Warning: {env_path} not found. Using default environment variables.")

import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import auth, yt_qa, speech
from app.core.config import get_settings
from app.core.utils import get_logger

settings = get_settings()
logger = get_logger()

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Application starting up...")
    try:
        yield
    except asyncio.CancelledError:
        pass
    finally:
        logger.info("Application shutting down...")

app = FastAPI(
    title=settings.app_name,
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(yt_qa.router)
app.include_router(speech.router)

@app.get("/health")
async def healthcheck():
    logger.info("Healthcheck ping")
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
        log_level="info"
    )

