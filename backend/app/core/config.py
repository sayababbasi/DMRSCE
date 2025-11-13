import os
from pathlib import Path
from typing import Optional


class Settings:
    """Application settings and configuration."""
    
    # Base paths
    BASE_DIR = Path(__file__).resolve().parent.parent.parent
    UPLOAD_DIR = BASE_DIR / "uploads"
    VECTOR_DB_DIR = BASE_DIR / "vector_db"
    DATA_DIR = BASE_DIR.parent / "data"
    MODELS_DIR = BASE_DIR.parent / "models"
    
    # Create directories
    UPLOAD_DIR.mkdir(exist_ok=True)
    VECTOR_DB_DIR.mkdir(exist_ok=True)
    (DATA_DIR / "youtube").mkdir(parents=True, exist_ok=True)
    
    # Application
    app_name: str = os.getenv("APP_NAME", "D-MRSCE Backend")
    API_TITLE = app_name
    API_VERSION = "1.0.0"
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    
    # JWT Settings
    jwt_secret_key: str = os.getenv(
        "JWT_SECRET_KEY",
        "your-secret-key-change-in-production-use-env-variable"
    )
    jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
    jwt_access_token_expire_minutes: int = int(
        os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "30")
    )
    
    # FFmpeg
    ffmpeg_path: Optional[str] = os.getenv("FFMPEG_PATH", None)
    
    # Model Paths
    whisper_model_path: Path = MODELS_DIR / "whisper" / "whisper-small"
    tts_model_path: Path = MODELS_DIR / "tts" / "en_vctk"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    
    # Embedding & Vector DB
    CHUNK_SIZE = 500
    CHUNK_OVERLAP = 100
    MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
    QDRANT_HOST = os.getenv("QDRANT_HOST", "localhost")
    QDRANT_PORT = int(os.getenv("QDRANT_PORT", "6333"))
    COLLECTION_NAME = "pdf_documents"
    VECTOR_SIZE = 384
    TOP_K_RESULTS = 3
    SIMILARITY_THRESHOLD = 0.7
    BATCH_SIZE = 8


_settings_instance: Optional[Settings] = None


def get_settings() -> Settings:
    """Get or create settings singleton instance."""
    global _settings_instance
    if _settings_instance is None:
        _settings_instance = Settings()
    return _settings_instance


# For backward compatibility
settings = Settings()
