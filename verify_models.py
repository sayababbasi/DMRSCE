import os
import sys
import time
from pathlib import Path

# Fix paths
sys.path.append("/app")

def check_task(name):
    print(f"\n[TEST] Verifying {name}...")

def pass_task(name):
    print(f"[PASS] {name} is working correctly.")

def fail_task(name, error):
    print(f"[FAIL] {name} failed: {error}")
    # Don't exit, try other tests

def main():
    print("=== D-MRSCE Model Verification Script ===")
    
    # 1. Environment
    check_task("Environment")
    try:
        import torch
        print(f"PyTorch version: {torch.__version__}")
        print(f"CUDA Available: {torch.cuda.is_available()}")
        cpu_count = os.cpu_count()
        print(f"CPU Count: {cpu_count}")
        pass_task("Environment")
    except ImportError as e:
        fail_task("Environment", e)

    # 2. TTS (MeloTTS)
    check_task("MeloTTS")
    try:
        from app.ml.speech.tts_melo import get_melo_tts
        tts = get_melo_tts()
        print("Synthesizing test audio...")
        output_path = "/models/tts/test_output.wav"
        tts.synthesize("Hello world, this is a test.", output_path)
        if os.path.exists(output_path):
            print(f"Audio generated at {output_path} ({os.path.getsize(output_path)} bytes)")
            pass_task("MeloTTS")
        else:
            fail_task("MeloTTS", "Output file not created")
    except Exception as e:
        fail_task("MeloTTS", e)

    # 3. Whisper
    check_task("Whisper")
    try:
        import whisper
        # Use tiny as fallback/default
        model_path = "/models/whisper/tiny.pt"
        if not os.path.exists(model_path):
             print("Locally missing tiny.pt, let's see if load_model finds it or downloads it.")
        
        # Load model
        model = whisper.load_model("tiny", download_root="/models/whisper")
        pass_task("Whisper")
    except Exception as e:
        fail_task("Whisper", e)

    # 4. Llama 3 (LLM)
    check_task("Llama 3 (CPU)")
    try:
        from llama_cpp import Llama
        model_path = "/models/llama3/llama-3-8b-instruct.Q4_K_M.gguf"
        if not os.path.exists(model_path):
             fail_task("Llama 3", f"Model file not found at {model_path}")
        else:
            print(f"Loading Llama 3 from {model_path}...")
            llm = Llama(
                model_path=model_path,
                n_ctx=512,
                n_threads=4, # CPU friendly
                n_gpu_layers=0,
                verbose=False
            )
            output = llm("Q: What is AI? A: ", max_tokens=32, stop=["Q:", "\n"], echo=True)
            print(f"Llama Output: {output['choices'][0]['text']}")
            pass_task("Llama 3")
    except Exception as e:
        fail_task("Llama 3", e)

    # 5. Embeddings
    check_task("Embeddings")
    try:
        from sentence_transformers import SentenceTransformer
        model_path = "/models/embeddings/paraphrase-multilingual-MiniLM-L12-v2"
        if not os.path.exists(model_path):
             fail_task("Embeddings", f"Model path not found at {model_path}")
        else:
            model = SentenceTransformer(model_path)
            embeddings = model.encode(["This is a test sentence."])
            print(f"Generated embedding shape: {embeddings.shape}")
            pass_task("Embeddings")
    except Exception as e:
        fail_task("Embeddings", e)

    print("\n=== Verification Complete ===")

if __name__ == "__main__":
    main()
