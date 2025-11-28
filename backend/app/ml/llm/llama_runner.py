import os
import threading
from pathlib import Path
from typing import Optional, List, Dict, Any, Union, Callable
from llama_cpp import Llama
from app.core.config import get_settings
from app.core.utils import get_logger

settings = get_settings()
logger = get_logger(__name__)

_model_lock = threading.Lock()
_llama_model: Optional[Llama] = None
_model_loaded = False
_loading_in_progress = False


def _get_llama_model_path() -> Path:
    model_dir = settings.MODELS_DIR / "llama3"
    model_dir.mkdir(parents=True, exist_ok=True)
    
    # Check for model file in directory (any .gguf file)
    model_files = list(model_dir.glob("*.gguf"))
    if model_files:
        # Prefer the configured model name, otherwise use first found
        configured_name = os.getenv("LLAMA_MODEL_NAME", "Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf")
        configured_path = model_dir / configured_name
        
        if configured_path.exists():
            return configured_path
        
        # Return first found model
        logger.info(f"Using found model: {model_files[0].name}")
        return model_files[0]
    
    # Default model name (updated for Llama-3.1)
    model_name = os.getenv("LLAMA_MODEL_NAME", "Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf")
    model_path = model_dir / model_name
    
    return model_path


def _download_llama_model(model_path: Path) -> bool:
    """
    Download Llama-3 model from HuggingFace
    Returns True if download successful, False otherwise
    """
    try:
        from huggingface_hub import hf_hub_download
        
        model_name = os.getenv("LLAMA_HF_REPO", "bartowski/Llama-3-8B-Instruct-GGUF")
        model_file = os.getenv("LLAMA_MODEL_FILE", "llama-3-8b-instruct.Q4_K_M.gguf")
        
        logger.info(f"Downloading Llama-3 model from HuggingFace: {model_name}/{model_file}")
        logger.info("This may take several minutes depending on your internet speed...")
        logger.info(f"Model size: ~4.5GB (Q4_K_M quantization)")
        
        # Download model
        downloaded_path = hf_hub_download(
            repo_id=model_name,
            filename=model_file,
            local_dir=str(model_path.parent),
            local_dir_use_symlinks=False
        )
        
        # Rename to standard name if needed
        if Path(downloaded_path).name != model_path.name:
            Path(downloaded_path).rename(model_path)
        
        logger.info(f"Model downloaded successfully to: {model_path}")
        return True
        
    except ImportError:
        logger.warning(
            "huggingface_hub not installed. Install it with: pip install huggingface_hub\n"
            "Or manually download the model and place it in: " + str(model_path.parent)
        )
        return False
    except Exception as e:
        logger.error(f"Failed to download model: {str(e)}")
        logger.info(
            f"Please manually download Llama-3 model and place it at: {model_path}\n"
            f"Recommended: llama-3-8b-instruct-Q4_K_M.gguf from HuggingFace"
        )
        return False


def _load_llama_model() -> Optional[Llama]:
    global _llama_model, _model_loaded, _loading_in_progress
    
    if _model_loaded and _llama_model is not None:
        return _llama_model
    
    with _model_lock:
        if _model_loaded and _llama_model is not None:
            return _llama_model
        
        if _loading_in_progress:
            logger.warning("Model loading already in progress, waiting...")
            import time
            for _ in range(30):
                time.sleep(0.5)
                if _model_loaded and _llama_model is not None:
                    return _llama_model
                if not _loading_in_progress:
                    break
            if not _model_loaded:
                raise RuntimeError("Model loading timeout or failed")
        
        _loading_in_progress = True
        
        try:
            model_path = _get_llama_model_path()
            
            # Check if model exists, if not try to download
            if not model_path.exists():
                logger.info(f"Model not found at {model_path}, attempting to download...")
                download_success = _download_llama_model(model_path)
                if not download_success:
                    raise FileNotFoundError(
                        f"Llama-3 model not found at {model_path}\n"
                        "Please download the model manually or install huggingface_hub"
                    )
            
            logger.info(f"Loading Llama-3.1 model from: {model_path}")
            logger.info(f"Model file: {model_path.name}")
            
            n_ctx = int(os.getenv("LLAMA_N_CTX", settings.LLM_N_CTX))
            n_threads = int(os.getenv("LLAMA_N_THREADS", settings.LLM_N_THREADS))
            n_gpu_layers = int(os.getenv("LLAMA_N_GPU_LAYERS", settings.LLM_N_GPU_LAYERS))
            
            if n_ctx > 1024:
                logger.warning(f"n_ctx={n_ctx} is large, reducing to 1024 for memory efficiency")
                n_ctx = 1024
            elif n_ctx < 256:
                logger.warning(f"n_ctx={n_ctx} is very small, setting to 256 minimum")
                n_ctx = 256
            
            try:
                import torch
                if torch.cuda.is_available() and n_gpu_layers == 0:
                    logger.info("CUDA available but n_gpu_layers=0. Set LLAMA_N_GPU_LAYERS to use GPU.")
            except ImportError:
                pass
            
            logger.info(f"Model parameters: n_ctx={n_ctx}, n_threads={n_threads}, n_gpu_layers={n_gpu_layers}")
            
            try:
                import gc
                gc.collect()
                
                _llama_model = Llama(
                    model_path=str(model_path),
                    n_ctx=n_ctx,
                    n_threads=n_threads,
                    n_gpu_layers=n_gpu_layers,
                    verbose=False,
                    use_mmap=True,
                    use_mlock=False,
                    n_batch=128,
                    n_ubatch=128,
                    logits_all=False,
                    embedding=False,
                )
            except Exception as e:
                error_str = str(e).lower()
                if "allocate" in error_str or "memory" in error_str or "buffer" in error_str:
                    logger.warning(f"Memory allocation failed with n_ctx={n_ctx}, trying smaller context...")
                    import gc
                    gc.collect()
                    
                    for retry_ctx in [512, 256, 128]:
                        try:
                            logger.info(f"Retrying with n_ctx={retry_ctx}")
                            _llama_model = Llama(
                                model_path=str(model_path),
                                n_ctx=retry_ctx,
                                n_threads=n_threads,
                                n_gpu_layers=n_gpu_layers,
                                verbose=False,
                                use_mmap=True,
                                use_mlock=False,
                                n_batch=64,
                                n_ubatch=64,
                                logits_all=False,
                                embedding=False,
                            )
                            _model_loaded = True
                            _loading_in_progress = False
                            logger.info(f"Model loaded successfully with n_ctx={retry_ctx}")
                            break
                        except Exception as retry_e:
                            if retry_ctx == 128:
                                logger.error(f"Failed to load model even with n_ctx=128: {str(retry_e)}")
                                raise RuntimeError(f"Model loading failed due to insufficient memory. Try: 1) Close other applications 2) Use smaller model 3) Reduce LLAMA_N_CTX to 128 or less") from retry_e
                            gc.collect()
                            continue
                else:
                    raise
            
            _model_loaded = True
            _loading_in_progress = False
            logger.info("Llama-3.1 model loaded successfully")
            
            return _llama_model
            
        except Exception as e:
            logger.error(f"Failed to load Llama-3 model: {str(e)}")
            _model_loaded = False
            _loading_in_progress = False
            raise RuntimeError(f"Llama-3 model loading failed: {str(e)}") from e


def get_llama_model() -> Optional[Llama]:
    """Get the loaded Llama-3 model instance"""
    return _load_llama_model()


def format_llama_prompt(
    system_prompt: str,
    user_message: str,
    context: Optional[str] = None
) -> str:
    """
    Format prompt for Llama-3.1 Instruct model
    Llama-3.1 uses specific chat format with special tokens
    """
    # Llama-3.1 chat format
    # <|begin_of_text|><|start_header_id|>system<|end_header_id|>
    # {system_prompt}<|eot_id|><|start_header_id|>user<|end_header_id|>
    # {user_message}<|eot_id|><|start_header_id|>assistant<|end_header_id|>
    
    prompt_parts = []
    
    # Begin of text (only once at the start)
    prompt_parts.append("<|begin_of_text|>")
    
    # System prompt
    if system_prompt:
        prompt_parts.append(f"<|start_header_id|>system<|end_header_id|>\n\n{system_prompt}<|eot_id|>")
    
    # Context (if provided)
    user_content = user_message
    if context:
        user_content = f"Context:\n{context}\n\nQuestion: {user_message}"
    
    # User message
    prompt_parts.append(f"<|start_header_id|>user<|end_header_id|>\n\n{user_content}<|eot_id|>")
    
    # Assistant header
    prompt_parts.append("<|start_header_id|>assistant<|end_header_id|>\n\n")
    
    return "".join(prompt_parts)


def generate_response(
    prompt: str,
    max_tokens: int = 512,
    temperature: float = 0.7,
    top_p: float = 0.9,
    top_k: int = 40,
    repeat_penalty: float = 1.1,
    stop: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Generate response using Llama-3 model
    
    Args:
        prompt: Formatted prompt string
        max_tokens: Maximum tokens to generate
        temperature: Sampling temperature (0.0 = deterministic, higher = more creative)
        top_p: Nucleus sampling parameter
        top_k: Top-k sampling parameter
        repeat_penalty: Penalty for repetition
        stop: List of stop sequences
    
    Returns:
        Dictionary with 'text', 'tokens', 'finish_reason', etc.
    """
    model = get_llama_model()
    if model is None:
        raise RuntimeError("Llama-3 model not loaded")
    
    # Default stop sequences for Llama-3
    if stop is None:
        stop = ["<|eot_id|>", "<|end_of_text|>", "\n\n\n"]
    
    try:
        response = model(
            prompt,
            max_tokens=max_tokens,
            temperature=temperature,
            top_p=top_p,
            top_k=top_k,
            repeat_penalty=repeat_penalty,
            stop=stop,
            echo=False,
        )
        
        # Extract generated text
        generated_text = response.get("choices", [{}])[0].get("text", "").strip()
        
        # Extract metadata
        usage = response.get("usage", {})
        
        result = {
            "text": generated_text,
            "tokens_generated": usage.get("completion_tokens", 0),
            "tokens_prompt": usage.get("prompt_tokens", 0),
            "tokens_total": usage.get("total_tokens", 0),
            "finish_reason": response.get("choices", [{}])[0].get("finish_reason", "stop"),
            "model": "llama-3.1-8b-instruct",
        }
        
        return result
        
    except ValueError as ve:
        raise RuntimeError(f"Text generation failed: {str(ve)}") from ve
    except Exception as e:
        logger.error(f"Generation failed: {str(e)}")
        raise RuntimeError(f"Text generation failed: {str(e)}") from e


def estimate_tokens(text: str) -> int:
    """
    Estimate token count for text (rough approximation)
    Llama-3 uses ~4 characters per token on average
    """
    return len(text) // 4


def truncate_context(context: str, max_tokens: int) -> str:
    """
    Truncate context to fit within token limit
    """
    estimated_tokens = estimate_tokens(context)
    if estimated_tokens <= max_tokens:
        return context
    
    # Truncate to fit
    max_chars = max_tokens * 4
    truncated = context[:max_chars]
    
    # Try to truncate at sentence boundary
    last_period = truncated.rfind('.')
    if last_period > max_chars * 0.8:  # If we can keep 80% of content
        truncated = truncated[:last_period + 1]
    
    logger.warning(f"Context truncated from ~{estimated_tokens} to ~{max_tokens} tokens")
    return truncated


def is_model_loaded() -> bool:
    """Check if model is loaded"""
    return _model_loaded and _llama_model is not None


def unload_model():
    global _llama_model, _model_loaded, _loading_in_progress
    
    with _model_lock:
        if _llama_model is not None:
            del _llama_model
            _llama_model = None
            _model_loaded = False
            _loading_in_progress = False
            logger.info("Llama-3 model unloaded")
