# 04 — Function Reference

## backend/main.py

### lifespan(app)
- Purpose: FastAPI async context manager for startup/shutdown lifecycle
- Startup: Runs DB migration (ADD COLUMN IF NOT EXISTS key_points JSONB on summary_logs)
- Shutdown: Calls _shutdown_transcription_executor() to cleanly stop thread pool
- Pattern: asynccontextmanager

### custom_openapi()
- Purpose: Customizes Swagger UI to add Bearer auth button
- Adds BearerAuth security scheme to OpenAPI schema
- Marks protected paths with {security: [{BearerAuth: []}]}
- Cached in app.openapi_schema to run only once

### healthcheck()
- URL: GET /health
- Returns: {"status": "ok"}
- Purpose: Simple liveness probe for monitoring systems

---

## backend/app/api/auth.py

### verify_password(plain_password, hashed_password)
- Uses: pwd_context.verify() (passlib bcrypt)
- Returns: bool (True if password matches)

### get_password_hash(password)
- Validates password not empty, not > 72 bytes (bcrypt limit)
- Uses: pwd_context.hash() (bcrypt with auto-generated salt)
- Returns: hashed string like "$..."

### signup(payload, db)
- POST /api/auth/signup
- Checks username uniqueness, email uniqueness
- Calls get_password_hash(), creates User record
- Returns: {message, username, email}

### login(payload, db)
- POST /api/auth/login
- Queries user by username, verifies password with bcrypt
- Creates JWT: {sub, user_id, iat, exp}
- Returns: {access_token, token_type}

### decode_token(token)
- Strips whitespace from token
- jose.jwt.decode() with verify_exp=True, leeway=60s
- Raises HTTP 401 for: empty token, expired, invalid signature, JWTError
- Returns: payload dict {sub, user_id, iat, exp}

### get_current_user_dependency(request, credentials, db)
- FastAPI dependency function for all protected routes
- Priority 1: HTTPBearer credentials (Swagger UI)
- Priority 2: Authorization header from request
- Calls decode_token(), queries user by username, checks is_active
- Returns: User ORM object

---

## backend/app/ml/embeddings/embedder.py

### Embedder.__init__(model_name)
- Loads SentenceTransformer model (local path or HuggingFace cache)
- Memory optimization: torch.float32, use_safetensors=True
- Sets self.dimension = embedding output size (384)

### Embedder.embed_text(text)
- Input: single string
- Returns: numpy array of shape (384,)
- Returns zeros array for empty text

### Embedder.embed_batch(texts, batch_size=32)
- Input: list of strings
- Returns: numpy array of shape (N, 384)
- Calls model.encode() with batch_size and convert_to_numpy=True

### Embedder.embed_chunks(chunks, batch_size=32)
- Input: list of chunk dicts with "text" key
- Processes in mini-batches, calls gc.collect() after each
- Adds "embedding" and "embedding_dimension" keys to each chunk
- Returns enriched chunk list

### Embedder.calculate_similarity(embedding1, embedding2)
- Cosine similarity: dot(A,B) / (norm(A) * norm(B))
- Returns: float 0.0-1.0

### get_embedder(model_name=None)
- Singleton factory: creates Embedder only once
- Returns cached _embedder_instance

---

## backend/app/ml/llm/llama_runner.py

### _get_llama_model_path()
- Returns Path to models/llama3/Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf
- Creates directory if needed

### _load_llama_model()
- Thread-safe (uses _model_lock) - prevents double loading
- Checks GGUF file exists (downloads if LLM_OFFLINE_MODE=false)
- Loads Llama() with: n_ctx, n_threads, n_gpu_layers, use_mmap=True
- If memory error: retries with smaller context (1024, then 512)
- Sets _model_loaded = True on success

### get_llama_model()
- Returns _llama_model singleton (calls _load_llama_model if needed)

### format_llama_prompt(system_prompt, user_message, context)
- Formats using Llama 3.1 chat tokens:
  <|start_header_id|>system<|end_header_id|>{system}<|eot_id|>
  <|start_header_id|>user<|end_header_id|>{context+question}<|eot_id|>
  <|start_header_id|>assistant<|end_header_id|>

### generate_response(prompt, max_tokens=512, temperature=0.7, ...)
- Acquires _model_lock before calling model()
- stream=True: yields tokens progressively
- Collects tokens into generated_text
- Stops at <|eot_id|> or <|end_of_text|>
- Returns: {text, tokens_generated, finish_reason, model}

### estimate_tokens(text)
- Approximation: len(text) // 4 characters per token

### truncate_context(context, max_tokens)
- Estimates tokens, truncates to max_chars
- Tries to truncate at sentence boundary (last period)

### is_model_loaded()
- Returns bool: True if _llama_model is not None and _model_loaded

### unload_model()
- Deletes _llama_model, resets flags (for memory management)

---

## backend/app/ml/rag/retrieval_engine.py

### QueryProcessor.preprocess_query(query)
- Cleans text (lowercase, strip special chars)
- Extracts keywords (non-stop-words, len > 2)
- Extracts entities (capitalized phrases, numbers, timestamps)
- Detects intent: explanation/how_to/reasoning/temporal/location/person/general
- Classifies type: question/summary/list/search

### QueryProcessor.expand_query(query, max_expansions=3)
- Returns original + keyword-only version + question variant
- Used to search multiple query forms

### Reranker.rerank(query, results, top_k, diversity_weight)
- Heuristic reranker (NOT the neural one)
- Scores = base_score*0.5 + keyword_overlap*0.2 + position_bonus*0.01 + length_score*0.1 + confidence*0.1
- Applies MMR diversity if diversity_weight > 0

### Reranker._apply_diversity(results, diversity_weight)
- MMR algorithm: greedily selects items maximizing relevance-diversity tradeoff
- Uses Jaccard word set similarity to measure chunk similarity

### RAGRetrievalEngine.__init__(...)
- Initializes: QueryProcessor, NeuralReranker, ContextCompressor, HyDEGenerator
- Creates QdrantVectorStore instances for PDF and YouTube collections
- Sets cache dict (max_size=100)

### RAGRetrievalEngine.retrieve(query, video_id, document_id, workspace_id, ...)
- Main 8-step RAG pipeline:
  1. HyDE expansion
  2. Embed query
  3. Dense Qdrant search (PDF and/or YouTube)
  4. Load DB chunks for BM25
  5. BM25 sparse search
  6. RRF fusion
  7. Neural cross-encoder rerank
  8. Context compression + optimization
- Caches results by MD5 hash key
- Returns: {query, chunks, retrieval_time, metadata{latency}}

### get_rag_engine()
- Singleton: creates RAGRetrievalEngine once
- Returns cached _rag_engine_instance

---

## backend/app/ml/rag/hybrid_search.py

### BM25Indexer.fit(chunks)
- Tokenizes all chunk texts (lowercase word tokenization)
- Builds BM25Okapi model on the corpus

### BM25Indexer.search(query, top_k=20)
- Tokenizes query, gets BM25 scores for all documents
- Returns top_k chunks sorted by sparse_score

### reciprocal_rank_fusion(dense_results, sparse_results, k=60, top_n=20)
- For each result in each list: rrf_scores[key] += 1/(k + rank + 1)
- Merges by key (chunk_id or MD5 of text)
- Returns top_n sorted by combined rrf_score

---

## backend/app/ml/rag/hyde.py

### HyDEGenerator.generate_hypothetical_document(query)
- System prompt: "Write a technical paragraph answering the question"
- Calls generate_response(temperature=0.2, max_tokens=256)
- Returns hypothetical answer text
- Falls back to original query on failure

---

## backend/app/ml/rag/cross_reranker.py

### NeuralReranker.__init__(model_name)
- Loads CrossEncoder from local path or downloads from HuggingFace
- Device: CUDA if available, else CPU

### NeuralReranker.rerank(query, chunks, top_n=5)
- Creates pairs: [[query, chunk_text], ...]
- model.predict(pairs) -> relevance scores
- Sorts by score, returns top_n with rerank_score added

---

## backend/app/ml/speech/whisper_infer.py

### _configure_pytorch_threads()
- If no CUDA: sets PyTorch threads to min(cpu_count, 6)
- Sets OMP_NUM_THREADS and MKL_NUM_THREADS env vars
- Enables MKL-DNN for CPU performance

### _get_device()
- Calls _configure_pytorch_threads()
- Returns "cuda" if available and configured, else "cpu"

### transcribe(audio_path, db, video_id, video_metadata)
- Loads Whisper model (from local models/whisper/ or downloads)
- If long audio: chunks into WHISPER_CHUNK_LENGTH_SECONDS segments
- model.transcribe() for each chunk
- Merges segments, saves to youtube_transcripts table
- Returns: {segments, text, language, duration}

---

## backend/app/ml/youtube/yt_pipeline.py

### _extract_youtube_id(url)
- Regex patterns for: youtube.com/watch?v=, youtu.be/, youtube.com/embed/, youtube.com/shorts/
- Returns 11-char video ID or None

### process_video(url, output_dir, db, user_id, ...)
- get_video_info(url) -> metadata
- download_audio(url, output_dir) -> MP3 path
- check_audio_quality(raw_audio) -> quality dict
- extract_wav(raw_audio, wav_output, 16000Hz) -> WAV path
- Creates/updates YouTubeVideo DB record
- Creates YouTubeAudioFile records (raw + processed)
- Returns: {raw_audio, wav_audio, video_info, video_record}

---

## backend/app/ml/study/study_generator.py

### StudyGenerator.__init__()
- Loads Llama model: self.llm = get_llama_model()

### StudyGenerator._call_llm(prompt, max_tokens=2048)
- Calls self.llm(prompt, max_tokens, temperature=0.7)
- Returns raw text from choices[0].text

### StudyGenerator._extract_json(text)
- Tries direct JSON parse first
- Falls back to regex: looks for [...] or {...} pattern
- Returns parsed JSON or None

### StudyGenerator.generate_flashcards(chunks, count=10)
- Combines first 5 chunks (max 3000 chars)
- Prompts LLM for JSON array of {front, back} pairs
- Validates: both keys present, returns up to count valid cards

### StudyGenerator.generate_quiz(chunks, difficulty, count=5, history)
- Same text preparation
- Adaptive: if difficulty=adaptive, analyzes history correct/total ratio
- Prompts for JSON array of {question, options[4], correct_index, explanation}
- Validates: 4 options, correct_index in 0-3

### StudyGenerator.generate_concept_map(chunks)
- Prompts for JSON {nodes: [{id, label, description}], edges: [{source, target, label}]}
- Validates structure, returns {nodes, edges}

---

## backend/app/api/study.py

### _get_chunks_text(source_type, source_id, db)
- For "pdf": queries PDFChunk by document_id -> returns text list
- For "youtube": queries YouTubeTranscriptChunk by video_id -> returns text list

### _leitner_next_review(box_level)
- intervals = {1:1, 2:3, 3:7, 4:14, 5:30} days
- Returns: datetime.now(UTC) + timedelta(days=intervals[box_level])

### review_flashcard(card_id, req, db, current_user)
- Correct: times_correct++, box_level = min(box_level+1, 5)
- Wrong: box_level = 1
- Updates next_review via _leitner_next_review()

### answer_question(session_id, req, db, current_user)
- Checks is_correct = (req.answer_index == question.correct_index)
- Updates session.correct_answers if correct
- Calculates score = (correct_answers / answered_count) * 100
- Sets completed_at if all questions answered

---

## frontend/contexts/AppContext.tsx

### initializeAuth()
- Reads access_token cookie
- If present: calls authService.getCurrentUser()
- If user returned: setAuthenticated(true), setUser(userInfo)
- If failed: setAuthenticated(false)
- Uses useRef to prevent concurrent calls

### refreshHistory()
- Calls youtubeAPI.list() and pdfAPI.list() concurrently via Promise.allSettled
- Updates videoHistory and pdfHistory state

### startProcessing(type)
- Creates AbortController
- Sets isProcessing=true, processingType=type

### cancelProcessing()
- Calls abortController.abort()
- Resets processing state

---

## frontend/services/api.ts

### getCookie(name)
- Parses document.cookie string to find a cookie by name
- Returns value string or null

### api (Axios instance)
- Base URL from NEXT_PUBLIC_API_URL env var
- Request interceptor: reads 'access_token' cookie, adds Authorization header
- Response interceptor: on 401, deletes cookies and redirects to login

### youtubeAPI.process(url, force)
- POST /api/youtube/process
- timeout: 60 minutes (video processing can be slow)

### pdfAPI.upload(file, onProgress)
- Creates FormData, uploads multipart
- Uses onUploadProgress callback to report upload %
