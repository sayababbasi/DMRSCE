import os
import requests
import sys

# Define URLs for MeloTTS English model
# Standard repo structure for myshell-ai/MeloTTS-English
FILES = {
    "config.json": "https://huggingface.co/myshell-ai/MeloTTS-English/resolve/main/config.json",
    "checkpoint.pth": "https://huggingface.co/myshell-ai/MeloTTS-English/resolve/main/checkpoint.pth"
}

DEST_DIR = r"d:/FYP/Project Code/DMRSCE-main/models/tts/EN"

def download_file(url, dest_path):
    print(f"Downloading {url} to {dest_path}...")
    try:
        response = requests.get(url, stream=True)
        response.raise_for_status()
        with open(dest_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        print(f"Successfully downloaded {dest_path}")
    except Exception as e:
        print(f"Error downloading {url}: {e}")
        sys.exit(1)

def main():
    if not os.path.exists(DEST_DIR):
        print(f"Creating directory {DEST_DIR}")
        os.makedirs(DEST_DIR)

    for filename, url in FILES.items():
        dest_path = os.path.join(DEST_DIR, filename)
        if os.path.exists(dest_path):
            print(f"File {filename} already exists, skipping.")
        else:
            download_file(url, dest_path)
    
    print("All files processed.")

if __name__ == "__main__":
    main()
