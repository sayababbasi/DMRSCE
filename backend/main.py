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

import os
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import auth, yt_qa, speech, history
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
        # Cleanup transcription thread pool executor
        try:
            from app.api.yt_qa import _shutdown_transcription_executor
            _shutdown_transcription_executor()
        except Exception as e:
            logger.warning(f"Error during transcription executor shutdown: {e}")

app = FastAPI(
    title=settings.app_name,
    lifespan=lifespan
)

# Configure OpenAPI security for Swagger UI
from fastapi.openapi.utils import get_openapi

def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title=settings.app_name,
        version="1.0.0",
        description="D-MRSCE Backend API",
        routes=app.routes,
    )
    
    # Add security scheme for Bearer token
    if "components" not in openapi_schema:
        openapi_schema["components"] = {}
    if "securitySchemes" not in openapi_schema["components"]:
        openapi_schema["components"]["securitySchemes"] = {}
    
    openapi_schema["components"]["securitySchemes"]["BearerAuth"] = {
        "type": "http",
        "scheme": "bearer",
        "bearerFormat": "JWT",
        "description": "JWT token from /api/auth/login. Click Authorize (🔒) button and paste your token with or without 'Bearer' prefix."
    }
    
    # Mark protected routes (all except auth and health)
    protected_paths = [
        "/api/youtube",
        "/api/speech",
        "/api/pdf"
    ]
    
    # Apply security to protected paths
    for path, path_item in openapi_schema.get("paths", {}).items():
        if any(path.startswith(protected) for protected in protected_paths):
            for method in path_item.keys():
                if method.lower() in ["get", "post", "put", "delete", "patch"]:
                    if "security" not in path_item[method]:
                        path_item[method]["security"] = [{"BearerAuth": []}]
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.openapi = custom_openapi

frontend_origin = os.getenv("FRONTEND_ORIGIN", "http://localhost:3000")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[frontend_origin, "http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(yt_qa.router)
app.include_router(speech.router)
app.include_router(history.router)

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

