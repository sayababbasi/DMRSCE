# 16 — Viva Questions Part 1

## SECTION 1: Basic Questions

**Q1. What does DM-RSCE stand for?**
A: Dynamic Multi-Modal Research Synthesis and Content Enrichment. An AI-powered research assistant that processes PDFs and YouTube videos with Q&A, summarization, and study aids — all offline.

**Q2. What problem does your project solve?**
A: Students spend hours reading PDFs or watching videos. DM-RSCE lets users ask questions in natural language and get accurate answers with citations, summaries, and AI study materials — without sending data to any cloud.

**Q3. What is RAG?**
A: Retrieval-Augmented Generation. Instead of relying on LLM training data alone, RAG RETRIEVES relevant document chunks first, then generates an answer grounded in that specific context — ensuring accuracy and citations.

**Q4. What is a Vector Database? Why Qdrant?**
A: A vector database stores text embeddings (numerical vectors) and finds similar vectors efficiently using ANN algorithms. Qdrant chosen for: open-source, local deployment, payload filtering (by document_id/video_id), and HNSW-based fast search.

**Q5. What are embeddings?**
A: Numerical representations of text (e.g., 384 floats). Semantically similar sentences have vectors close in space. Model: paraphrase-multilingual-MiniLM-L12-v2 (384 dimensions, multilingual, 120MB).

**Q6. What LLM is used and why local?**
A: Meta Llama 3.1 8B Instruct in GGUF Q4_K_M format (~4.5GB). Run locally for: privacy (data never leaves machine), no API costs, offline capability, CPU inference via llama-cpp-python.

**Q7. What is GGUF format?**
A: GPT-Generated Unified Format for quantized LLM models. Quantization reduces precision (float32 to 4-bit) to shrink size and speed up CPU inference. Q4_K_M = 4-bit K-means quantization — good balance of speed and quality.

**Q8. What is Whisper?**
A: OpenAI speech recognition model trained on 680K hours of multilingual audio. Uses Transformer encoder-decoder architecture. Audio → mel spectrograms → encoder → decoder → text tokens. Auto-detects language, handles accents.

**Q9. What is MeloTTS?**
A: Text-to-speech model by MyShell AI. Uses VITS (Variational Inference with adversarial learning for end-to-end TTS) architecture. Multi-speaker English VCTK model produces natural-sounding audio.

**Q10. What is BM25?**
A: Best Match 25 — lexical ranking algorithm based on term frequency and inverse document frequency. Catches exact keyword matches that semantic search misses. Combined with vector search = hybrid search for better recall.
## SECTION 2: Intermediate Technical Questions

**Q11. What is Reciprocal Rank Fusion (RRF)?**
A: Merges multiple ranked lists. Formula: RRF(d) = sum(1/(k+rank_of_d)) where k=60. Documents appearing high in both dense AND sparse rankings get highest combined scores. Used to merge BM25 + Qdrant results.

**Q12. What is HyDE?**
A: Hypothetical Document Embeddings. LLM generates a hypothetical answer to the query, that answer is embedded (not the query itself). The hypothesis is longer and domain-specific, matching relevant chunks better.

**Q13. Cross-Encoder vs Bi-Encoder?**
A: Bi-encoder encodes query and doc separately — fast (pre-computed), less accurate. Cross-encoder takes query+doc concatenated as input — slower but much more accurate. We use cross-encoder/ms-marco-MiniLM-L-6-v2 to rerank top 20 results.

**Q14. How does Leitner Spaced Repetition work?**
A: 5 boxes with intervals: Box1=1day, Box2=3days, Box3=7days, Box4=14days, Box5=30days. Correct answer: box_level++ (max 5), review pushed out. Wrong answer: box_level=1, review tomorrow.

**Q15. How does adaptive quiz difficulty work?**
A: If past score >= 80%: generate hard questions. >= 50%: medium. < 50%: easy questions with hints. LLM prompt is adjusted accordingly.

**Q16. How are PDFs chunked?**
A: Sliding window: chunk_size=500 tokens, overlap=50 tokens. PyMuPDF extracts text per page, NLTK splits on sentence boundaries.

**Q17. How are YouTube transcripts chunked?**
A: Time-based, not token-based. Adjacent Whisper segments merged into 30-120 second windows with overlap. Preserves start_time/end_time for timestamp citations.

**Q18. How does thread safety work for LLM?**
A: threading.Lock() (_model_lock) acquired before model() call and released after. Prevents concurrent requests from corrupting model state.

**Q19. How does transcription avoid blocking the async event loop?**
A: asyncio.get_event_loop().run_in_executor(ThreadPoolExecutor) runs Whisper in a separate thread. The event loop continues handling other requests. 3600s timeout prevents hung transcriptions.

**Q20. Why Singleton pattern for ML models?**
A: Loading takes 10-60 seconds, uses GBs of RAM. Singleton loads once and reuses. Without it, every API call would reload from disk — unusably slow.

## SECTION 3: Advanced Questions

**Q21. Explain the composite unique constraint on youtube_videos.**
A: UNIQUE(user_id, video_id) — same YouTube video can be added by multiple users (so video_id alone cannot be unique), but one user cannot add the same video twice.

**Q22. What is JSONB in PostgreSQL?**
A: Binary JSON type. Faster than JSON (binary storage), supports indexing on JSON keys, allows operators like -> (get key) and @> (containment). Used for sources, key_points, options arrays.

**Q23. What is cascade='all, delete-orphan' in SQLAlchemy?**
A: When parent is deleted, all child records delete automatically. delete-orphan cleans up children without parents. Example: deleting User deletes all their videos, workspaces, history.

**Q24. What is HNSW used by Qdrant?**
A: Hierarchical Navigable Small World — graph-based ANN algorithm. Multi-layer graph where upper layers have long-range connections, lower layers have local ones. O(log N) search with >95% recall.

**Q25. What design patterns are used?**
A: Singleton (ML models), Repository (crud_pdf.py), Dependency Injection (FastAPI Depends), Strategy (different chunking for PDF vs YouTube), Factory (get_embedder() etc.), Pipeline (YouTube processing), Context Object (AppContext React).

**Q26. What is MMR (Maximal Marginal Relevance)?**
A: mmr_score = relevance - (diversity_weight * (1-diversity)). Balances relevance and diversity. Prevents returning 5 near-identical chunks. Selects items that are relevant AND different from already-selected items.

**Q27. How does bcrypt work?**
A: One-way hash: generates random salt, combines with password, hashes using Blowfish cipher (multiple rounds). Stored as single string (salt + hash). Cannot be reversed. Each password has unique salt (rainbow table attacks fail).

**Q28. What is the JWT payload in this system?**
A: {sub: username, user_id: id, iat: issued_at_timestamp, exp: expiry_timestamp}. Signed with HMAC-SHA256. Verified on every request.

**Q29. How does CORS work here?**
A: Backend allows only whitelisted origins (localhost:3000, production domain). Browser sends preflight OPTIONS request. Backend adds Access-Control-Allow-Origin headers. Prevents unauthorized cross-origin requests.

**Q30. What happens when LLM model file is missing?**
A: If LLM_OFFLINE_MODE=true, raises FileNotFoundError with clear message. If false, attempts HuggingFace Hub download. System fails gracefully with meaningful error.

## SECTION 4: Library Questions

**Q31. What does yt-dlp do?**  A: Downloads YouTube audio (best quality MP3/M4A). Handles age restrictions, various URL formats, extracts metadata.
**Q32. What does PyMuPDF (fitz) do?**  A: Opens PDFs, extracts text/images/metadata per page.
**Q33. What is librosa?**  A: Audio analysis library — loads audio at specified sample rates.
**Q34. What is pydantic?**  A: Data validation library. FastAPI uses it to validate request/response JSON schemas automatically.
**Q35. What is uvicorn?**  A: ASGI server that runs FastAPI (like Gunicorn for WSGI apps).
**Q36. What is static_ffmpeg?**  A: Python package that bundles FFmpeg binary and adds it to PATH automatically.
**Q37. What is loguru?**  A: Python logging with better formatting and simpler API than standard logging.
**Q38. What is peft?**  A: Parameter-Efficient Fine-Tuning — for LoRA adapter support (commented out, planned for future).
**Q39. What is @monaco-editor/react?**  A: Monaco code editor (VS Code editor) embedded in React — used for code review feature.
**Q40. What is canvas-confetti?**  A: Confetti animation effects shown when quiz score is high.

## SECTION 5: Performance & Security

**Q41. Biggest performance bottleneck?**  A: LLM inference on CPU — 2-8 minutes for 400 tokens. GPU (n_gpu_layers > 0) would reduce to seconds.
**Q42. How is memory efficiency maintained for embeddings?**  A: Process in batches of 32, gc.collect() after each batch, torch.set_num_threads(1) during loading, safetensors format, memory-mapped loading.
**Q43. RAG cache strategy?**  A: In-memory dict, max 100 entries. Key = MD5 hash of (query, video_id, doc_id, workspace_id, top_k). FIFO eviction when full.
**Q44. SQL injection protection?**  A: SQLAlchemy ORM uses parameterized queries — user input never interpolated into SQL strings directly.
**Q45. Why not store JWT in localStorage?**  A: localStorage vulnerable to XSS. Cookies with HttpOnly flag (should be set in production) cannot be read by JavaScript.

## SECTION 6: Code Review Feature

**Q46. What is the code review feature?**
A: Users paste code, select language (Python, JavaScript, etc.), and the LLM reviews it. Uses Monaco Editor (VS Code editor in browser). Backend endpoint: POST /api/code/review. LLM provides feedback on bugs, improvements, and best practices.

## SECTION 7: Workspace Feature

**Q47. What is a Workspace?**
A: Groups multiple PDFs and YouTube videos together. Q&A searches across ALL documents in the workspace simultaneously. Useful for research projects combining multiple sources.

**Q48. How does workspace Q&A work differently?**
A: RAG engine receives workspace_id. Queries all PDFs and videos in that workspace at once. Qdrant search uses OR filters across multiple document filenames and video IDs.

## SECTION 8: Model Architecture

**Q49. Describe the embedding model architecture.**
A: paraphrase-multilingual-MiniLM-L12-v2 — 12-layer MiniLM Transformer, 384 output dimensions. Trained on paraphrase mining in 50+ languages. Input: any text, output: 384-dim normalized vector.

**Q50. Describe Llama 3.1 8B architecture.**
A: 8 billion parameter decoder-only Transformer. Rotary Position Embeddings (RoPE), Grouped Query Attention (GQA), SwiGLU activations. Fine-tuned for instruction following. Q4_K_M quantization reduces to ~4.5GB from original 16GB.
