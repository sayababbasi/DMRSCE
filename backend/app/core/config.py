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
        "local-dev-secret-key-change-in-production"
    )
    jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
    jwt_access_token_expire_minutes: int = int(
        os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "1440")
    )
    
    ffmpeg_path: Optional[str] = os.getenv("FFMPEG_PATH", None)
    whisper_model_path: Path = MODELS_DIR / "whisper" / "whisper-base"  
    tts_model_path: Path = MODELS_DIR / "tts" / "tts_models--en--ljspeech--vits"
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "paraphrase-multilingual-MiniLM-L12-v2")
    
    @property
    def embedding_model_path(self) -> Optional[str]:
        """Get local embedding model path if exists, otherwise return model name for cache"""
        local_model_path = self.MODELS_DIR / "embeddings" / "paraphrase-multilingual-MiniLM-L12-v2"
        if local_model_path.exists() and local_model_path.is_dir():
            return str(local_model_path)
        return self.embedding_model
    
    CHUNK_SIZE = 500
    CHUNK_OVERLAP = 50
    MAX_FILE_SIZE = 50 * 1024 * 1024
    QDRANT_HOST = os.getenv("QDRANT_HOST", "localhost")
    QDRANT_PORT = int(os.getenv("QDRANT_PORT", "6333"))
    QDRANT_GRPC_PORT = int(os.getenv("QDRANT_GRPC_PORT", "6334"))
    QDRANT_PREFER_GRPC = os.getenv("QDRANT_PREFER_GRPC", "false").lower() == "true"
    QDRANT_USE_MEMORY = os.getenv("QDRANT_USE_MEMORY", "false").lower() == "true"
    COLLECTION_NAME = "pdf_documents"
    YOUTUBE_COLLECTION_NAME = os.getenv("YOUTUBE_COLLECTION_NAME", "youtube_transcripts")
    VECTOR_SIZE = int(os.getenv("VECTOR_SIZE", "384"))
    TOP_K_RESULTS = 3
    SIMILARITY_THRESHOLD = 0.5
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
    WHISPER_TRANSCRIPTION_TIMEOUT = int(os.getenv("WHISPER_TRANSCRIPTION_TIMEOUT", "3600"))  # 60 minutes timeout  
    
    # LLM Settings
    LLM_MODEL_TYPE = os.getenv("LLM_MODEL_TYPE", "llama").lower() 
    LLM_MODEL_PATH = os.getenv("LLM_MODEL_PATH", None)
    LLM_N_CTX = int(os.getenv("LLM_N_CTX", "4096"))
    # optimizing threads for CPU
    try:
        import multiprocessing
        default_threads = max(1, multiprocessing.cpu_count() - 2) # Leave 2 cores for system/backend
    except:
        default_threads = 4
        
    LLM_N_THREADS = int(os.getenv("LLM_N_THREADS", str(default_threads)))
    LLM_N_GPU_LAYERS = int(os.getenv("LLM_N_GPU_LAYERS", "0")) 
    LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.7")) 
    LLM_TOP_P = float(os.getenv("LLM_TOP_P", "0.9")) 
    LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "256"))  # Reduced for faster responses  
    LLM_REPEAT_PENALTY = float(os.getenv("LLM_REPEAT_PENALTY", "1.1"))  
    
    # LLM Model Download Settings
    LLAMA_MODEL_NAME = os.getenv("LLAMA_MODEL_NAME", "llama-3-8b-instruct-q4_K_M.gguf")
    LLAMA_HF_REPO = os.getenv("LLAMA_HF_REPO", "bartowski/Llama-3-8B-Instruct-GGUF")
    LLAMA_MODEL_FILE = os.getenv("LLAMA_MODEL_FILE", "llama-3-8b-instruct.Q4_K_M.gguf")
    
    # Context Management
    LLM_MAX_CONTEXT_TOKENS = int(os.getenv("LLM_MAX_CONTEXT_TOKENS", "4096"))  # Max context tokens
    LLM_SYSTEM_PROMPT_TOKENS = int(os.getenv("LLM_SYSTEM_PROMPT_TOKENS", "200"))  # System prompt tokens

_settings_instance: Optional[Settings] = None


def get_settings() -> Settings:
    global _settings_instance
    if _settings_instance is None:
        _settings_instance = Settings()
    return _settings_instance
