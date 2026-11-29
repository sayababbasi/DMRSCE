# 14 -- RAG Pipeline Deep Dive

## What is RAG?
Retrieval-Augmented Generation. Instead of asking the LLM to answer from training data alone, we:
1. RETRIEVE relevant chunks from the user's actual documents
2. GENERATE an answer from those chunks using the LLM

Benefits:
- Accurate, document-specific answers
- Source citations (which chunk the info came from)
- No hallucination about the document content
- Works with any new document without retraining

---

## RAG Pipeline Steps (8 Steps in retrieve())

### Step 1: Query Preprocessing
QueryProcessor.preprocess_query(query):
- Lowercase, strip special chars
- Extract keywords (words > 2 chars, not stop words)
- Detect intent: explanation/how_to/reasoning/temporal/location/general
- Classify type: question/summary/list/search

QueryProcessor.expand_query(query):
- Returns original query + keyword-only version + question variant
- Multiple forms searched to improve recall

### Step 2: HyDE (Hypothetical Document Embeddings)
HyDEGenerator.generate_hypothetical_document(query):
- Asks LLM: "Write a technical paragraph answering: {query}"
- LLM generates a full hypothetical answer (temperature=0.2 for consistency)
- This hypothetical is embedded (not the original query)
- WHY: Short user query ("what is LSTM?") vs long document text creates embedding mismatch. The hypothesis is in the same "language" as the document.
- FALLBACK: If LLM fails, use original query

### Step 3: Dense Search (Semantic)
QdrantVectorStore.search():
- Embed the HyDE hypothetical document (or original query)
- Qdrant cosine similarity search
- Returns top 50 chunks with similarity scores
- Filter: by youtube_video_id or document_filename

### Step 4: Sparse Search (Lexical)
BM25Indexer.fit(all_chunks_from_db).search(query):
- Load all chunks from PostgreSQL for the specified document
- Build BM25Okapi index on chunk texts
- Search with tokenized query
- Returns top 50 chunks with sparse_score

Why both dense AND sparse?
- Dense: "what is a neural network?" matches "deep learning architectures" (semantic)
- Sparse: "LSTM" matches exactly "LSTM" even if embedding similarity is lower
- Combined: best of both worlds = higher recall

### Step 5: Reciprocal Rank Fusion (RRF)
reciprocal_rank_fusion(dense_results, sparse_results, k=60, top_n=20):
- For each document d, get its rank in dense list (rank_dense) and sparse list (rank_sparse)
- RRF_score(d) = 1/(60 + rank_dense + 1) + 1/(60 + rank_sparse + 1)
- Documents appearing in BOTH lists get additive scores
- k=60: prevents top-ranked items from dominating too much
- Returns merged list of top 20 candidates

Example:
- Chunk A: rank 1 in dense, rank 3 in sparse
  Score = 1/61 + 1/63 = 0.0164 + 0.0159 = 0.0323
- Chunk B: rank 1 in dense, not in sparse
  Score = 1/61 + 0 = 0.0164
- Chunk A wins because it appears in both!

### Step 6: Neural Cross-Encoder Reranking
NeuralReranker.rerank(query, candidates, top_n=10):
- Create pairs: [(query, chunk1_text), (query, chunk2_text), ...]
- CrossEncoder.predict(pairs) -> relevance scores
- Model: cross-encoder/ms-marco-MiniLM-L-6-v2
- Sort by rerank_score descending
- Return top 10

Why cross-encoder after RRF?
- Bi-encoder (used for initial search) is fast but less accurate
- Cross-encoder sees query+doc together -> understands interactions
- Too slow for all chunks -> applied only to top 20 candidates

### Step 7: Context Compression
ContextCompressor.compress(query, chunks):
- For each chunk: score sentences for relevance to query
- Remove sentences below threshold
- Remove near-duplicate sentences (high Jaccard similarity)
- Combine remaining sentences back into compressed chunk text
- WHY: Removes noise, lets LLM see more relevant information within token budget

### Step 8: Context Optimization
Reranker._optimize_context_size(chunks, max_tokens):
- Estimate tokens: len(text) / 4 chars per token
- Sum tokens of all chunks
- If total > budget: trim last chunks to fit
- Ensures LLM context window is not exceeded

---

## Caching Strategy
RAGRetrievalEngine uses in-memory cache:
- Key: MD5 hash of (query, video_id, document_id, workspace_id, top_k)
- Value: full retrieve() result dict
- Max size: 100 entries (FIFO eviction)
- Cache hit: return immediately, skip all 8 steps
- WHY: Same question asked again (common in conversation) returns instantly

---

## Prompt Construction (format_qa_prompt)
System message: PDF_QA_SYSTEM_PROMPT or YOUTUBE_QA_SYSTEM_PROMPT
- Instructs LLM to use context
- Instructs to cite with [Excerpt N] format
- Instructs to use general knowledge if context is empty
- Handles English and Urdu responses

Context formatting:
- "Context:"
- "[Excerpt 1]: {chunk1_text} (source: page X)"
- "[Excerpt 2]: {chunk2_text} (start: 02:34)"
- etc.

Chat history (if provided):
- Prior user/assistant turns included before current question
- Enables follow-up questions

---

## Evaluation Metrics (evaluator.py)
After each Q&A, metrics are calculated and saved to evaluation_logs:
- Faithfulness: Is the answer supported by the retrieved context?
- Answer Relevance: Is the answer relevant to the question?
- Context Precision: Of retrieved chunks, what fraction are actually relevant?
- Context Recall: What fraction of needed information was retrieved?
- MRR (Mean Reciprocal Rank): Average of 1/rank of first correct result
- Latency breakdown: embedding_ms, search_ms, rerank_ms, generation_ms, total_ms

---

## RAG for YouTube vs PDF
Same pipeline, different Qdrant collection:
- PDF: searches 'pdf_documents' collection, filters by document_filename
  -> Sources include page numbers: "page 12 of document"
- YouTube: searches 'youtube_transcripts' collection, filters by youtube_video_id
  -> Sources include timestamps: "at 02:34 in video"

---

## Why Not Fine-Tuning Instead of RAG?
Fine-tuning problems:
1. Expensive: requires GPU, hours/days of training
2. Static: model must be retrained for each new document
3. Hallucination risk: model may blend multiple documents
4. No citations: cannot point to exact source location

RAG advantages:
1. No training cost: works with any document immediately
2. Dynamic: new documents added instantly
3. Accurate: answer grounded in specific retrieved text
4. Citations: exact source chunks returned to user
5. Privacy-preserving: documents stay local, not embedded in model weights
