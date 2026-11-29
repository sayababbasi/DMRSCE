# 12 -- ML Models Documentation

## Model 1: Llama 3.1 8B Instruct (Local LLM)

### Overview
- Model: Meta-Llama-3.1-8B-Instruct
- Format: GGUF (Q4_K_M quantization)
- Size: ~4.5 GB on disk
- Path: models/llama3/Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf
- Library: llama-cpp-python 0.2.90

### Architecture
- 8 billion parameters
- Decoder-only Transformer
- 32 attention heads, 8 KV heads (Grouped Query Attention)
- RoPE (Rotary Position Embeddings) base=10000.0
- SwiGLU activation function
- 4096-token context window (native), extended possible

### Configuration
- n_ctx=1024 (context window in tokens)
- n_threads=8 (CPU threads for inference)
- n_gpu_layers=0 (CPU only, no GPU offloading)
- use_mmap=True (memory-mapped file - loads pages on demand)
- n_batch=64 (CPU-optimized batch size)
- rope_freq_base=10000.0 (standard RoPE frequency)
- verbose=False (suppress progress bars)

### Quantization (Q4_K_M)
- 4-bit quantization with K-means grouping
- 'M' = medium size (middle balance of quality vs speed)
- Weight precision reduced from float32 (4 bytes) to ~0.5 bytes per param
- Trade-off: ~5% quality loss vs 8x memory reduction
- Original: 16GB float16 -> Quantized: 4.5GB

### Usage
- Q&A generation (main answers)
- Summarization (video/PDF summaries)
- HyDE hypothetical document generation
- Flashcard generation (JSON output)
- Quiz question generation (JSON output)
- Concept map extraction (JSON output)
- Code review

### Chat Template (Llama 3.1 format)
Format:
<|begin_of_text|><|start_header_id|>system<|end_header_id|>
{SYSTEM_PROMPT}<|eot_id|>
<|start_header_id|>user<|end_header_id|>
{USER_MESSAGE}<|eot_id|>
<|start_header_id|>assistant<|end_header_id|>

Stop tokens: <|eot_id|>, <|end_of_text|>

### Thread Safety
threading.Lock() acquired before model() call, released after.
Prevents concurrent corruption of model state.

---

## Model 2: Whisper (ASR)

### Overview
- Source: OpenAI Whisper
- Sizes used: base (74M params) or tiny (39M params, fallback)
- Path: models/whisper/base.pt
- Library: openai-whisper

### Architecture
- Transformer encoder-decoder
- Encoder: Audio -> mel spectrogram -> encoder layers
- Decoder: Token-by-token text generation
- Trained on 680K hours multilingual audio
- 99 languages supported

### Configuration for YouTube transcription
- fp16=False (CPU, no GPU)
- verbose=False
- beam_size=3
- best_of=3
- temperature=0.0 (deterministic, greedy decoding)
- condition_on_previous_text=True
- language=None (auto-detect)
- word_timestamps=False (not needed for chunking)
- no_speech_threshold=0.6 (filter silence)
- logprob_threshold=-1.0

### Configuration for quick transcription (microphone input)
- beam_size=1, best_of=1 (faster)
- temperature=0.0
- condition_on_previous_text=False
- word_timestamps=False

### Long Audio Handling
- WHISPER_CHUNK_LENGTH_SECONDS=600 (10 minutes threshold)
- If audio > 600s: split into 600s chunks with 15s overlap
- Process each chunk separately (prevents OOM)
- Merge results: deduplicate overlapping segments by timestamp

### Output
- Segment: {text, start, end, avg_logprob, no_speech_prob}
- text: transcribed text for that segment
- avg_logprob: confidence (higher = more confident)
- no_speech_prob: probability it's silence (filter if > threshold)

---

## Model 3: paraphrase-multilingual-MiniLM-L12-v2 (Embeddings)

### Overview
- Source: HuggingFace sentence-transformers
- Path: models/embeddings/paraphrase-multilingual-MiniLM-L12-v2/
- Library: sentence-transformers 3.1.1
- Output: 384-dimensional dense vectors

### Architecture
- MiniLM: distilled from larger BERT-like models
- 12 Transformer encoder layers
- Multilingual: trained on 50+ languages
- Trained for paraphrase/semantic similarity detection
- Mean pooling over token embeddings -> sentence embedding

### Why 384 dimensions?
- Balance of expressiveness vs storage cost
- 384 floats = 1536 bytes per vector
- 1M vectors = ~1.4GB storage in Qdrant

### Performance
- Encoding speed: ~2000 sentences/sec on CPU
- Memory: ~120MB loaded model
- Quality: Excellent for semantic search in multilingual settings

---

## Model 4: ms-marco-MiniLM-L-6-v2 (Cross-Encoder Reranker)

### Overview
- Source: HuggingFace cross-encoder
- Path: models/reranker/ms-marco-MiniLM-L-6-v2/
- Library: sentence-transformers (CrossEncoder class)
- Output: Scalar relevance score (logit, no fixed range)

### Architecture
- BERT-style encoder (MiniLM)
- 6 Transformer layers
- Input: [query] [SEP] [passage] concatenated
- Output: single logit (positive = relevant)
- Trained on MS MARCO passage retrieval dataset (500K+ pairs)

### How it differs from bi-encoder
- Bi-encoder: encode independently -> cosine similarity (fast but less accurate)
- Cross-encoder: encode jointly -> see interactions (slower, more accurate)
- Cross-encoder cannot pre-compute document embeddings

### Usage in system
- Input: top 20 candidates from RRF
- Output: top 10 reranked by neural relevance
- Latency: ~100-500ms for 20 pairs on CPU

---

## Model 5: MeloTTS (Text-to-Speech)

### Overview
- Source: MyShell AI MeloTTS
- Model: VCTK multi-speaker English
- Library: melo>=0.1.0
- Output: WAV or MP3 audio

### Architecture (VITS)
- Variational Inference with adversarial learning for Text-to-Speech
- Text encoder (BERT-like)
- Stochastic duration predictor
- Flow-based decoder
- Discriminator for adversarial training
- End-to-end: text -> audio waveform directly

### Multi-speaker
- VCTK dataset: 110 English speakers (various accents)
- Speaker embedding selects which speaker voice to use
- API exposes: GET /api/speech/speakers for available speaker list

### Configuration
- language="EN" (default)
- speaker_idx: 0-based index of speaker
- speed: 0.5 to 2.0 (default 1.0)
- Max text: 1000 characters (enforced in code)

---

## Model Loading Strategy (Singleton Pattern)

All models use the singleton pattern to load once and reuse:

Python example (embedder.py):
- _embedder_instance = None (module-level global)
- get_embedder(): if None -> create Embedder() -> cache -> return cached

Thread safety for Llama:
- _model_lock = threading.Lock() (acquired before load and generate)
- _model_loading = False (prevents race condition during loading)
- _model_loaded = False (tracks completion)

Memory management:
- Models stay in RAM until server restart (or unload_model() called)
- gc.collect() called after embedding batches
- torch.set_num_threads() limits CPU parallelism

---

## Model Download Logic

If model not found locally:
- Embedder: auto-downloads from HuggingFace cache
- Whisper: auto-downloads to models/whisper/
- Llama: downloads from HuggingFace Hub if LLM_OFFLINE_MODE=false, else raises FileNotFoundError
- CrossEncoder: auto-downloads to models/reranker/
- MeloTTS: auto-downloads to models/tts/ (TTS_HOME env var)
