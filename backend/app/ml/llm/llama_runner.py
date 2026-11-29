import os
import threading
from pathlib import Path
from typing import Optional, List, Dict, Any, Callable
try:
    from llama_cpp import Llama
except ImportError:
    Llama = None
    print("Warning: llama_cpp not installed. LLM features will be disabled.")
from app.core.config import get_settings
from app.core.utils import get_logger

settings = get_settings()
logger = get_logger(__name__)

_model_lock = threading.Lock()
_llama_model: Optional[Llama] = None  # GGUF model
_model_loaded = False
_loading_in_progress = False
# LoRA adapter support (commented - will uncomment after fine-tuning)
# _model_type: Optional[str] = None  # "gguf" or "huggingface"
# _hf_tokenizer = None


def _get_llama_model_path() -> Path:
    model_dir = settings.MODELS_DIR / "llama3"
    model_dir.mkdir(parents=True, exist_ok=True)
    
    # Default model name
    model_name = os.getenv("LLAMA_MODEL_NAME", "Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf")
    model_path = model_dir / model_name
    
    return model_path


# LoRA adapter support (commented - will uncomment after fine-tuning)
# def _check_lora_adapters() -> Optional[Path]:
#     """Check if LoRA adapters exist"""
#     model_dir = settings.MODELS_DIR / "llama3"
#     lora_path = model_dir / "llama3_finetuned"
#     
#     if lora_path.exists() and lora_path.is_dir():
#         adapter_config = lora_path / "adapter_config.json"
#         adapter_model = lora_path / "adapter_model.bin"
#         
#         if adapter_config.exists() and adapter_model.exists():
#             logger.info(f"Found LoRA adapters at: {lora_path}")
#             return lora_path
#     
#     return None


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


# LoRA adapter support (commented - will uncomment after fine-tuning)
# def _load_huggingface_model_with_lora(lora_path: Path):
#     """Load HuggingFace model with LoRA adapters"""
#     try:
#         from transformers import AutoModelForCausalLM, AutoTokenizer
#         from peft import PeftModel
#         import torch
#         
#         logger.info("Loading HuggingFace model with LoRA adapters...")
#         
#         # Base model name (same as used in Colab)
#         base_model_name = "meta-llama/Meta-Llama-3.1-8B-Instruct"
#         
#         # Check if we should use 4-bit quantization
#         use_4bit = os.getenv("USE_4BIT_QUANTIZATION", "true").lower() == "true"
#         
#         if use_4bit:
#             try:
#                 from transformers import BitsAndBytesConfig
#                 quant_config = BitsAndBytesConfig(
#                     load_in_4bit=True,
#                     bnb_4bit_compute_dtype=torch.float16,
#                     bnb_4bit_use_double_quant=True,
#                     bnb_4bit_quant_type="nf4"
#                 )
#                 logger.info("Loading base model with 4-bit quantization...")
#                 base_model = AutoModelForCausalLM.from_pretrained(
#                     base_model_name,
#                     quantization_config=quant_config,
#                     device_map="auto",
#                     torch_dtype=torch.float16,
#                     trust_remote_code=True
#                 )
#             except ImportError:
#                 logger.warning("bitsandbytes not available, loading without quantization")
#                 base_model = AutoModelForCausalLM.from_pretrained(
#                     base_model_name,
#                     device_map="auto",
#                     torch_dtype=torch.float16,
#                     trust_remote_code=True
#                 )
#         else:
#             base_model = AutoModelForCausalLM.from_pretrained(
#                 base_model_name,
#                 device_map="auto",
#                 torch_dtype=torch.float16,
#                 trust_remote_code=True
#             )
#         
#         # Load LoRA adapters
#         logger.info(f"Loading LoRA adapters from: {lora_path}")
#         model = PeftModel.from_pretrained(base_model, str(lora_path))
#         model.eval()  # Set to evaluation mode
#         
#         # Load tokenizer
#         tokenizer = AutoTokenizer.from_pretrained(str(lora_path))
#         if tokenizer.pad_token is None:
#             tokenizer.pad_token = tokenizer.eos_token
#         
#         logger.info("✅ HuggingFace model with LoRA adapters loaded successfully!")
#         return model, tokenizer
#         
#     except ImportError as e:
#         logger.error(f"Required packages not installed: {e}")
#         logger.info("Install with: pip install transformers peft accelerate bitsandbytes")
#         raise
#     except Exception as e:
#         logger.error(f"Failed to load HuggingFace model: {str(e)}")
#         raise


def _load_llama_model() -> Optional[Llama]:
    global _llama_model, _model_loaded, _loading_in_progress
    
    if Llama is None:
        logger.warning("Llama-3 model cannot be loaded because llama_cpp is not installed")
        return None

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
            # LoRA adapter support (commented - will uncomment after fine-tuning)
            # # First, check if LoRA adapters exist
            # lora_path = _check_lora_adapters()
            # 
            # if lora_path:
            #     # Load HuggingFace model with LoRA adapters
            #     try:
            #         model, tokenizer = _load_huggingface_model_with_lora(lora_path)
            #         global _model_type, _hf_tokenizer
            #         _llama_model = model
            #         _hf_tokenizer = tokenizer
            #         _model_type = "huggingface"
            #         _model_loaded = True
            #         _loading_in_progress = False
            #         logger.info("✅ Using fine-tuned HuggingFace model with LoRA adapters")
            #         return _llama_model
            #     except Exception as e:
            #         logger.warning(f"Failed to load HuggingFace model with LoRA: {str(e)}")
            #         logger.info("Falling back to GGUF model...")
            #         # Continue to GGUF loading
            
            # Load GGUF model (current active)
            model_path = _get_llama_model_path()
            
            # Check offline mode setting
            llm_offline_mode = os.getenv("LLM_OFFLINE_MODE", "true").lower() == "true"
            
            # Check if model exists
            if not model_path.exists():
                if llm_offline_mode:
                    raise FileNotFoundError(
                        f"LLM model not found at: {model_path}\n"
                        f"Offline mode enabled (LLM_OFFLINE_MODE=true).\n"
                        f"Please download model manually and place at this location.\n"
                        f"Required model: Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf\n"
                        f"Expected location: {model_path}"
                    )
                else:
                    logger.info(f"Model not found at {model_path}, attempting to download...")
                    download_success = _download_llama_model(model_path)
                    if not download_success:
                        raise FileNotFoundError(
                            f"Llama-3 model not found at {model_path}\n"
                            "Please download the model manually or install huggingface_hub"
                        )
            
            logger.info(f"Loading Llama-3.1 GGUF model from: {model_path}")
            logger.info(f"Model file: {model_path.name}")
            
            n_ctx = int(os.getenv("LLAMA_N_CTX", settings.LLM_N_CTX))
            n_threads = int(os.getenv("LLAMA_N_THREADS", settings.LLM_N_THREADS))
            n_gpu_layers = int(os.getenv("LLAMA_N_GPU_LAYERS", settings.LLM_N_GPU_LAYERS))
            
            # Allow larger context windows for better summaries (up to 4096)
            # Only reduce if extremely large (4096+) for memory safety
            if n_ctx > 4096:
                logger.warning(f"n_ctx={n_ctx} is very large, capping at 4096 for memory safety")
                n_ctx = 4096
            elif n_ctx < 1024:
                # 512 is too small for RAG/QA. 1024 is optimized for CPU speed while maintaining quality.
                logger.info(f"n_ctx={n_ctx} is too small for QA, increasing to 1024 for CPU-optimized performance")
                n_ctx = 1024
            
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
                
                # Optimize batch size for CPU performance
                # Smaller batch = faster on CPU but slightly more memory efficient
                optimal_batch = 64 if n_gpu_layers == 0 else 128  # CPU vs GPU optimized
                
                _llama_model = Llama(
                    model_path=str(model_path),
                    n_ctx=n_ctx,
                    n_threads=n_threads,
                    n_gpu_layers=n_gpu_layers,
                    verbose=False,
                    use_mmap=True,  # Memory-mapped file loading
                    use_mlock=False,
                    n_batch=optimal_batch,  # Optimized for CPU
                    n_ubatch=optimal_batch,  # Match batch size
                    logits_all=False,  # Don't compute logits for all tokens
                    embedding=False,
                    # Rope scaling for better long context (if supported)
                    rope_freq_base=10000.0,
                    rope_freq_scale=1.0,
                )
            except Exception as e:
                error_str = str(e).lower()
                if "allocate" in error_str or "memory" in error_str or "buffer" in error_str:
                    logger.warning(f"Memory allocation failed with n_ctx={n_ctx}, trying smaller context...")
                    import gc
                    gc.collect()
                    
                    # Try 1024 (minimum usable for QA), then 512 (bare minimum)
                    for retry_ctx in [1024, 512]:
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
                            if retry_ctx == 512:
                                logger.error(f"Failed to load model even with n_ctx=512: {str(retry_e)}")
                                raise RuntimeError(f"Model loading failed due to insufficient memory. Try: 1) Close other applications 2) Use smaller model 3) Reduce LLAMA_N_CTX") from retry_e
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
    """Get the loaded Llama-3 model instance (GGUF)"""
    return _load_llama_model()

# LoRA adapter support (commented - will uncomment after fine-tuning)
# def get_model_type() -> Optional[str]:
#     """Get the current model type: 'gguf' or 'huggingface'"""
#     return _model_type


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
    
    # Begin of text (handled by model/tokenizer automatically)
    # prompt_parts.append("<|begin_of_text|>")
    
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
    Generate response using Llama-3 model (GGUF or HuggingFace with LoRA)
    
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
    
    # LoRA adapter support (commented - will uncomment after fine-tuning)
    # model_type = get_model_type()
    
    # Default stop sequences for Llama-3
    # Removed "\n\n\n" to prevent early stopping in summaries
    # Only stop on actual end tokens, not on multiple newlines (which are normal in formatted text)
    if stop is None:
        stop = ["<|eot_id|>", "<|end_of_text|>"]
    
    try:
        # LoRA adapter support (commented - will uncomment after fine-tuning)
        # if model_type == "huggingface":
        #     # HuggingFace model with LoRA adapters
        #     global _hf_tokenizer
        #     if _hf_tokenizer is None:
        #         raise RuntimeError("Tokenizer not loaded for HuggingFace model")
        #     
        #     # Tokenize input
        #     inputs = _hf_tokenizer(prompt, return_tensors="pt")
        #     if hasattr(model, "device"):
        #         inputs = {k: v.to(model.device) for k, v in inputs.items()}
        #     
        #     # Generate
        #     import torch
        #     with torch.no_grad():
        #         outputs = model.generate(
        #             **inputs,
        #             max_new_tokens=max_tokens,
        #             temperature=temperature,
        #             top_p=top_p,
        #             top_k=top_k,
        #             do_sample=temperature > 0.0,
        #             pad_token_id=_hf_tokenizer.eos_token_id,
        #             eos_token_id=_hf_tokenizer.convert_tokens_to_ids(["<|eot_id|>"])[0] if "<|eot_id|>" in _hf_tokenizer.get_vocab() else _hf_tokenizer.eos_token_id,
        #         )
        #     
        #     # Decode
        #     generated_text = _hf_tokenizer.decode(outputs[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True).strip()
        #     
        #     # Calculate tokens
        #     prompt_tokens = inputs["input_ids"].shape[1]
        #     generated_tokens = outputs[0].shape[0] - prompt_tokens
        #     
        #     result = {
        #         "text": generated_text,
        #         "tokens_generated": generated_tokens,
        #         "tokens_prompt": prompt_tokens,
        #         "tokens_total": prompt_tokens + generated_tokens,
        #         "finish_reason": "stop",
        #         "model": "llama-3.1-8b-instruct-finetuned",
        #     }
        #     
        #     return result
        
        # GGUF model (current active)
        # Optimize for faster generation on CPU
        with _model_lock:
            response = model(
                prompt,
                max_tokens=max_tokens,
                temperature=temperature,
                top_p=top_p,
                top_k=min(top_k, 20),
                repeat_penalty=repeat_penalty,
                stop=stop,
                echo=False,
                mirostat_mode=0,
                tfs_z=1.0,
                typical_p=1.0,
                stream=True,
            )
            
            import sys
            sys.stdout.write("\n[LLM Generation Start]\n")
            sys.stdout.flush()
            
            generated_text = ""
            finish_reason = "stop"
            for chunk in response:
                token = chunk["choices"][0].get("text", "")
                generated_text += token
                sys.stdout.write(token)
                sys.stdout.flush()
                if chunk["choices"][0].get("finish_reason"):
                    finish_reason = chunk["choices"][0].get("finish_reason")
            
            sys.stdout.write("\n[LLM Generation End]\n")
            sys.stdout.flush()
        
        generated_text = generated_text.strip()
        estimated_tokens = int(len(generated_text) / 4)
        
        result = {
            "text": generated_text,
            "tokens_generated": estimated_tokens,
            "tokens_prompt": 0,
            "tokens_total": estimated_tokens,
            "finish_reason": finish_reason,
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
            # LoRA adapter support (commented - will uncomment after fine-tuning)
            # _hf_tokenizer = None
            # _model_type = None
            _model_loaded = False
            _loading_in_progress = False
            logger.info("Llama-3 model unloaded")
