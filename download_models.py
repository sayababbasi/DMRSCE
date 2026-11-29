import os
import requests
import shutil
import sys

# Paths
BASE_DIR = r"d:/FYP/Project Code/DMRSCE-main/models"
EMBEDDING_DIR = os.path.join(BASE_DIR, "embeddings", "paraphrase-multilingual-MiniLM-L12-v2")
LLAMA_DIR = os.path.join(BASE_DIR, "llama3")

# Files to download for embeddings (minimal set for sentence-transformers)
EMBEDDING_FILES = {
    "config.json": "https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/resolve/main/config.json",
    "model.safetensors": "https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/resolve/main/model.safetensors",
    "tokenizer.json": "https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/resolve/main/tokenizer.json",
    "vocab.txt": "https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/resolve/main/vocab.txt",
    "tokenizer_config.json": "https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/resolve/main/tokenizer_config.json",
    "special_tokens_map.json": "https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/resolve/main/special_tokens_map.json",
    "modules.json": "https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/resolve/main/modules.json"
}

def download_file(url, dest_path):
    print(f"Downloading {url} to {dest_path}...")
    try:
        if os.path.exists(dest_path):
            print(f"File {dest_path} already exists. Skipping.")
            return
            
        response = requests.get(url, stream=True)
        response.raise_for_status()
        with open(dest_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        print(f"Successfully downloaded {dest_path}")
    except Exception as e:
        print(f"Error downloading {url}: {e}")
        # Don't exit, try next file

def main():
    # 1. Download Embeddings
    if not os.path.exists(EMBEDDING_DIR):
        os.makedirs(EMBEDDING_DIR)
    
    print("--- Downloading Embedding Model ---")
    for filename, url in EMBEDDING_FILES.items():
        dest_path = os.path.join(EMBEDDING_DIR, filename)
        download_file(url, dest_path)

    # 2. Fix Llama 3 Filename
    print("\n--- Checking Llama 3 Filename ---")
    current_llama = os.path.join(LLAMA_DIR, "Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf")
    target_llama = os.path.join(LLAMA_DIR, "llama-3-8b-instruct.Q4_K_M.gguf")
    
    if os.path.exists(current_llama):
        if not os.path.exists(target_llama):
            print(f"Renaming {current_llama} to {target_llama} to match config...")
            try:
                os.rename(current_llama, target_llama)
                print("Renamed successfully.")
            except Exception as e:
                print(f"Failed to rename: {e}")
        else:
            print(f"Target file {target_llama} already exists. Skipping rename.")
    elif os.path.exists(target_llama):
        print(f"Llama 3 model found at {target_llama}")
    else:
        print("WARNING: Llama 3 model not found in directory!")

    print("\nDone.")

if __name__ == "__main__":
    main()
