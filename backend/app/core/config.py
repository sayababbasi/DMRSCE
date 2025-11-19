import os
from pathlib import Path
from typing import Optional


class Settings:
    BASE_DIR = Path(__file__).resolve().parent.parent.parent
    UPLOAD_DIR = BASE_DIR / "uploads"
    VECTOR_DB_DIR = BASE_DIR / "vector_db"
    DATA_DIR = BASE_DIR.parent / "data"
    MODELS_DIR = BASE_DIR.parent / "models"
    
    UPLOAD_DIR.mkdir(exist_ok=True)
    VECTOR_DB_DIR.mkdir(exist_ok=True)
    (DATA_DIR / "youtube").mkdir(parents=True, exist_ok=True)
    
    app_name: str = os.getenv("APP_NAME", "D-MRSCE Backend")
    API_TITLE = app_name
    API_VERSION = "1.0.0"
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    
    POSTGRES_HOST = os.getenv("POSTGRES_HOST", "localhost")
    POSTGRES_PORT = int(os.getenv("POSTGRES_PORT", "5432"))
    POSTGRES_USER = os.getenv("POSTGRES_USER", "postgres")
    POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "postgres")
    POSTGRES_DB = os.getenv("POSTGRES_DB", "dmrce_db")
    
    @property
    def database_url(self) -> str:
        return f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
    
    jwt_secret_key: str = os.getenv(
        "JWT_SECRET_KEY",
        "your-secret-key-change-in-production-use-env-variable"
    )
    jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
    jwt_access_token_expire_minutes: int = int(
        os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "30")
    )
    
    ffmpeg_path: Optional[str] = os.getenv("FFMPEG_PATH", None)
    whisper_model_path: Path = MODELS_DIR / "whisper" / "whisper-base"  
    tts_model_path: Path = MODELS_DIR / "tts" / "en_vctk"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    
    CHUNK_SIZE = 500
    CHUNK_OVERLAP = 100
    MAX_FILE_SIZE = 50 * 1024 * 1024
    QDRANT_HOST = os.getenv("QDRANT_HOST", "localhost")
    QDRANT_PORT = int(os.getenv("QDRANT_PORT", "6333"))
    COLLECTION_NAME = "pdf_documents"  # For PDF documents
    YOUTUBE_COLLECTION_NAME = os.getenv("YOUTUBE_COLLECTION_NAME", "youtube_transcripts")  # For YouTube transcripts
    VECTOR_SIZE = 384  # Dimension for all-MiniLM-L6-v2 embedding model
    TOP_K_RESULTS = 3
    SIMILARITY_THRESHOLD = 0.7
    BATCH_SIZE = 8

    WHISPER_MODEL_SIZE = os.getenv("WHISPER_MODEL_SIZE", "base") 
    WHISPER_DEVICE = os.getenv("WHISPER_DEVICE", "auto")
    WHISPER_OFFLINE_MODE = os.getenv("WHISPER_OFFLINE_MODE", "false").lower() == "true"  
    WHISPER_CHUNK_LENGTH_SECONDS = int(os.getenv("WHISPER_CHUNK_LENGTH_SECONDS", "600")) 
    WHISPER_LONG_FILE_THRESHOLD_SECONDS = int(os.getenv("WHISPER_LONG_FILE_THRESHOLD_SECONDS", "600"))  
    WHISPER_OVERLAP_SECONDS = int(os.getenv("WHISPER_OVERLAP_SECONDS", "15"))  
    WHISPER_MAX_MEMORY_MB = int(os.getenv("WHISPER_MAX_MEMORY_MB", "2048")) 
    WHISPER_ENABLE_CHUNKING = os.getenv("WHISPER_ENABLE_CHUNKING", "true").lower() == "true"
    WHISPER_MAX_CHUNKS = int(os.getenv("WHISPER_MAX_CHUNKS", "100"))
    WHISPER_BEAM_SIZE = int(os.getenv("WHISPER_BEAM_SIZE", "1")) 
    WHISPER_BEST_OF = int(os.getenv("WHISPER_BEST_OF", "1"))  
    WHISPER_TEMPERATURE = float(os.getenv("WHISPER_TEMPERATURE", "0.0"))  
    WHISPER_COMPRESSION_RATIO_THRESHOLD = float(os.getenv("WHISPER_COMPRESSION_RATIO_THRESHOLD", "2.4"))  
    WHISPER_LOGPROB_THRESHOLD = float(os.getenv("WHISPER_LOGPROB_THRESHOLD", "-1.0"))  

_settings_instance: Optional[Settings] = None


def get_settings() -> Settings:
    global _settings_instance
    if _settings_instance is None:
        _settings_instance = Settings()
    return _settings_instance
