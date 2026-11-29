# D-MRSCE Enterprise RAG Implementation Roadmap
**Final Year Project (FYP) & Production Integration Guide**

This document serves as the master implementation blueprint for upgrading the **DMRSCE (Deep Multimodal Retrieval Summarization and Chat Engine)** into an enterprise-grade, citation-aware research assistant with integrated performance evaluation metrics and interactive active-learning features.

---

## 📌 Implementation Phase Matrix

```mermaid
graph TD
    subgraph Phase 1 [Phase 1: Advanced RAG Core]
        P1_1[Workspace DB Schema] --> P1_2[Hybrid Search: Dense + Sparse]
        P1_2 --> P1_3[Query Expansion: HyDE]
        P1_3 --> P1_4[Cross-Encoder Reranking]
        P1_4 --> P1_5[Context Compression]
        P1_5 --> P1_6[Citation-Aware Engine]
        P1_6 --> P1_7[Workspace Multi-Doc Query]
    end

    subgraph Phase 2 [Phase 2: Evaluation & Latency Analytics]
        P2_1[RAG Accuracy Judges] --> P2_2[Retrieval Metrics: Hit Rate / MRR]
        P2_2 --> P2_3[Inference Latency Breakdowns]
        P2_3 --> P2_4[Evaluation Logs DB]
        P2_4 --> P2_5[Evaluation Dashboard UI]
    end

    subgraph Phase 3 [Phase 3: Interactive Study Aids]
        P3_1[Recall Flashcards] --> P3_2[Adaptive MCQ Quizzes]
        P3_2 --> P3_3[Interactive Mind Maps]
        P3_3 --> P3_4[Study Analytics Dashboard]
    end

    subgraph Phase 4 [Phase 4: Summarization & Interaction Suite]
        P4_1[Meeting Minutes Extractor] --> P4_2[Translation Pipeline]
        P4_2 --> P4_3[Feedback System: Upvote/Downvote]
        P4_3 --> P4_4[Conversation Memory]
        P4_4 --> P4_5[Token Streaming Responses]
        P4_5 --> P4_6[Query Suggestions]
    end

    Phase 1 --> Phase 2
    Phase 2 --> Phase 3
    Phase 3 --> Phase 4
```

---

## 🛠️ Global Package & Library Requirements

Prior to starting code implementations, install these libraries across the backend and frontend modules:

### Backend Python Packages (`backend/requirements.txt`)
```txt
rank_bm25>=0.2.2        # Sparse lexical retrieval for hybrid search
sentence-transformers   # Cross-encoder loading & neural reranking
pynvml>=11.5.0          # NVIDIA GPU hardware utilization tracking
networkx>=3.1           # Graph data structure processing for mind maps
psutil>=5.9.5           # Local operating system resource profiling (CPU/RAM)
```

### Frontend npm Packages (`frontend/package.json`)
```bash
npm install @xyflow/react lucide-react canvas-confetti @types/canvas-confetti recharts
```
*(Note: `@xyflow/react` is the modern flow rendering engine. `recharts` is used to build the responsive evaluation and study dashboards).*

---

## 🥇 Phase 1: Advanced RAG Optimization & Engine Core (Priority 1)

This phase establishes the foundational enterprise RAG pipeline, incorporating hybrid search, query rewriting, reranking, and context compression.

```
User Query
    ↓
HyDE (Hypothetical Document Embeddings) Query Expansion
    ↓
┌───────────────────────┴───────────────────────┐
▼                                               ▼
Dense Vector Retrieval (Qdrant)       Sparse Lexical Retrieval (BM25)
└───────────────────────┬───────────────────────┘
                        ▼
          Reciprocal Rank Fusion (RRF)
                        ▼
         Cross-Encoder Neural Reranking
                        ▼
               Context Compression
                        ▼
             Citation Annotation
                        ▼
               Llama-3.1 Generation
```

### Step 1.1: Workspace Database Schema
Enable grouping of multiple PDFs and YouTube Videos inside isolated workspaces.
- **Files to Modify**: `backend/app/db/models.py`
- **Database Model Additions**:
  ```python
  class Workspace(Base):
      __tablename__ = "workspaces"
      
      id = Column(Integer, primary_key=True, index=True)
      user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
      name = Column(String(100), nullable=False)
      description = Column(Text)
      created_at = Column(DateTime(timezone=True), server_default=func.now())
      
      owner = relationship("User", backref="workspaces")
      pdfs = relationship("PDFDocument", backref="workspace")
      videos = relationship("YouTubeVideo", backref="workspace")
  ```
- **DB Migrations**: Extend foreign key links `workspace_id` (Integer, nullable) inside both `pdf_documents` and `youtube_videos` tables.

### Step 1.2: Hybrid Search Integration (Dense + Sparse)
Combines semantic vector matching (Qdrant) with precise keyword lookup (BM25) to prevent failure on technical codes, names, and formulas.
- **Files to Create**: `backend/app/ml/rag/hybrid_search.py`
- **Logic**:
  1. Instantiates a fast in-memory `BM25Okapi` index using chunks from the selected document(s).
  2. Queries Qdrant dense vector database for Top-50 matches.
  3. Queries BM25 model for Top-50 lexical matches.
  4. Merges candidate lists using **Reciprocal Rank Fusion (RRF)**:
     $$RRF\_Score(d) = \sum_{m \in M} \frac{1}{60 + Rank_m(d)}$$
  5. Returns chunks sorted by highest RRF score.

### Step 1.3: Query Expansion (HyDE)
Implements Hypothetical Document Embeddings (HyDE) to bridge the vocabulary gap between questions and documents.
- **Files to Create**: `backend/app/ml/rag/hyde.py`
- **Logic**: 
  - Before searching, passes the user query to Llama-3.1 with a prompt: *"Write a paragraph answering the question: '{query}'"*.
  - Feeds Llama's hypothetical response into the embedding model, using the resulting vector to query Qdrant. (This aligns search parameters closer to actual document structures).

### Step 1.4: Cross-Encoder Neural Reranking
Passes merged chunks through a deep semantic model to assess true relevancy.
- **Files to Create**: `backend/app/ml/rag/cross_reranker.py`
- **Logic**: Load `BAAI/bge-reranker-base` locally. Score each candidate chunk against the expanded query. Keep only the top 10 most relevant segments.

### Step 1.5: Context Compression
Reduces token bloat and improves generation speed by removing noise from retrieved chunks.
- **Files to Create**: `backend/app/ml/rag/compressor.py`
- **Logic**: Iterates through the top 10 reranked chunks. Runs a mini LLM check or prompt to extract only the sentences that directly answer the query. Reduces context size by up to 60%, leaving the top 3-4 dense, highly relevant passages.

### Step 1.6: Citation-Aware Engine
Guarantees trust by highlighting the exact provenance of every factual claim.
- **Files to Modify**: `backend/app/ml/llm/llama_runner.py`
- **Logic**: Instructs Llama-3.1 to construct answers with references (e.g. `[Doc 1, Page 12]`, `[Video 2, 04:15]`).
- **Data Schema**: Every API response must return:
  ```json
  {
    "answer": "ResNets introduce skip connections [1]...",
    "citations": [
      {
        "id": 1,
        "source": "Deep Residual Learning.pdf",
        "page": 12,
        "chunk_index": 4
      }
    ]
  }
  ```

### Step 1.7: Workspace Multi-Document Querying
Enables querying multiple documents simultaneously.
- **Backend API** (`backend/app/api/workspace.py`):
  * `POST /api/workspaces` (create)
  * `POST /api/workspaces/{id}/documents` (link document)
  * `POST /api/workspaces/{id}/query` (scrapes vectors with a Qdrant filter targeting `workspace_id` to run Phase 1 RAG).

---

## 🥈 Phase 2: Evaluation & Latency Analytics (Priority 2)

Moving evaluation to Phase 2 ensures you collect solid, empirical results to defend your thesis.

### Step 2.1: RAG Evaluation Metrics Engine
Builds automated judges inside the backend to verify generation accuracy.
- **Files to Create**: `backend/app/ml/rag/evaluator.py`
- **Metrics Calculated**:
  - **Faithfulness**: Percent of generated claims that are supported by the reference documents.
  - **Answer Relevance**: Semantic match between user query and generated response.
  - **Context Precision**: The proportion of relevant chunks retrieved in top positions.
  - **Context Recall**: The proportion of expected information that was successfully retrieved.

### Step 2.2: Retrieval Quality Metrics (Hit Rate & MRR)
Tracks how well the search algorithm performs mathematically.
- **Metrics Calculated**:
  - **Hit Rate**: Score of 1 if the expected relevant passage is present in top-K results, else 0.
  - **Mean Reciprocal Rank (MRR)**:
    $$MRR = \frac{1}{\text{Rank of first relevant chunk}}$$

### Step 2.3: Detailed Latency Breakdowns
Measure system speeds at different stages of the RAG pipeline.
- **Latency Fields tracked**:
  * Embedding generation latency
  * Vector Database search latency
  * Reranking latency
  * Generation latency (tokens/sec)
  * Overall pipeline latency.

### Step 2.4: Evaluation Log Storage
- **Database Schema**: Add `EvaluationLog` model in `backend/app/db/models.py`:
  ```python
  class EvaluationLog(Base):
      __tablename__ = "evaluation_logs"
      id = Column(Integer, primary_key=True)
      query_id = Column(Integer, ForeignKey("query_logs.id"))
      faithfulness = Column(Float)
      answer_relevance = Column(Float)
      context_precision = Column(Float)
      context_recall = Column(Float)
      mrr = Column(Float)
      
      # Latency breakdowns (in milliseconds)
      embedding_ms = Column(Integer)
      search_ms = Column(Integer)
      rerank_ms = Column(Integer)
      generation_ms = Column(Integer)
      total_ms = Column(Integer)
  ```

### Step 2.5: Evaluation Dashboard UI
- **Frontend UI** (`frontend/app/dashboard/admin/page.tsx`): 
  - Features responsive charts (line/bar graphs using `recharts`) showing accuracy trends.
  - Displays a latency breakdown graph, helpful for comparing CPU vs. GPU running speeds.

---

## 🥉 Phase 3: Interactive Study Aids (Priority 3)

This phase turns the codebase into an active study environment.

### Step 3.1: Flashcards Generator (Leitner Spaced Repetition)
- **Database Schema**: Add `StudyFlashcard` model tracking:
  * `front_text`, `back_text`
  * `box_level` (1 to 5, implementing Leitner spaced-repetition rules)
  * `next_review` timestamp.
- **Backend API**:
  * `POST /api/quiz/flashcards/generate/{document_id}`: Runs Llama-3.1 to generate JSON card pairs, saving them to the DB.
  * `POST /api/quiz/flashcards/{card_id}/review`: Updates `box_level` and `next_review` based on user evaluation.
- **Frontend UI** (`frontend/app/dashboard/flashcards/page.tsx`): 3D-flipping cards (CSS `perspective` & `transform-style: preserve-3d`).

### Step 3.2: MCQ Quiz Generator with Adaptive Difficulty
Dynamically alters questions based on user skill level.
- **Logic**:
  - Categories: *Easy*, *Medium*, *Hard*, *Adaptive*.
  - In *Adaptive* mode, the backend tracks the quiz session score. If the user answers correctly, the API prompts Llama-3.1 to generate a harder question. If incorrect, Llama-3.1 generates a simpler question with hints.
- **Backend Route**: `POST /api/quiz/adaptive/question` (takes history of correct/incorrect status and yields the next question).

### Step 3.3: Cytoscape/React Flow Mind Maps
Builds a conceptual map of the document.
- **Backend extractor** (`backend/app/ml/utils/concept_graph.py`):
  - Prompts Llama-3.1 to extract node topics and edge verb connections, formatting them to Cytoscape/ReactFlow JSON structures:
    ```json
    {
      "nodes": [{"id": "n1", "data": {"label": "Transformer"}}],
      "edges": [{"id": "e1", "source": "n1", "target": "n2", "label": "uses"}]
    }
    ```
- **Frontend UI** (`frontend/app/dashboard/mindmap/page.tsx`): Render interactive node canvas maps using `@xyflow/react`.

### Step 3.4: Study Analytics Dashboard
- **Frontend UI**: Graph dashboards plotting:
  * Overall test accuracy
  * Topic weakness alerts
  * Total time spent reviewing
  * Information retention rates.

---

## 🏁 Phase 4: Summarization & Interaction Suite (Priority 4)

Adds interactive enhancements, memory, and final optimizations.

### Step 4.1: Meeting Minutes & Action Items Extractor
Format video transcripts into standard business reports.
- **Backend API** (`POST /summarize/meeting_minutes`): Prompts Llama-3.1 to parse transcripts into meeting date, attendees list, decisions reached, and an action items table.

### Step 4.2: Translation Pipeline
Enables translation of documents and vector queries, allowing users to query documents written in foreign languages.

### Step 4.3: User Feedback Loop (Likes/Dislikes)
Enables direct feedback on AI answers to optimize retrieval.
- **Database Schema**: Add `feedback` (Boolean: 1 for helpful, 0 for not helpful) to the QA history tables.
- **Frontend UI**: Thumb up/down icons next to chatbot answers.

### Step 4.4: Conversation Memory
Tracks long-term chat session states.
- **Database Schema**: Add `ChatSession` (uuid, user_id, workspace_id, title) and `ChatMessage` (id, session_id, role, text) models.
- **Inference logic**: Passes previous conversation turns to Llama-3.1 during QA.

### Step 4.5: Token Streaming Responses
Improves user experience by streaming tokens as they are generated.
- **Backend Endpoint** (`GET /api/chat/stream`): Uses FastAPI's `StreamingResponse` to stream token bytes using Server-Sent Events (SSE).
- **Frontend Hook**: Reads the streaming body chunks in real-time, feeding the UI character by character.

### Step 4.6: Query Suggestions
- **Logic**: Returns 3 context-aware query suggestions based on document content (e.g. *"Summarize Chapter 2"*, *"List core definitions"*).

---

## ⚡ Production Stack Setup & Script Commands

To verify and migrate the database schema changes, run these setup scripts:

```powershell
# 1. Update backend requirements
pip install -r backend/requirements.txt

# 2. Run Database Migrations (SQLAlchemy schema initialization)
python backend/app/db/init_local_db.py

# 3. Spin up local testing environment via Docker-Compose
docker-compose -f deployment/docker-compose.yml up --build -d
```

---

## 🎓 BS AI Thesis & Presentation Guide

Implementing this roadmap provides structured, quantitative data to validate your thesis:

| Thesis Chapter | Suggested Content Mapping |
| :--- | :--- |
| **Chapter 3: Methodology** | - Multi-stage RAG pipeline design (HyDE → Hybrid search → RRF → Cross-Encoder reranker → Context Compressor). |
| **Chapter 4: Implementation** | - Visual UI design screenshots (Mind Maps, Adaptive Quizzes).<br/>- Leitner spaced-repetition flashcard database schema architectures. |
| **Chapter 5: Evaluation & Results** | - Empirical data comparing **Hybrid vs. Dense** (using Hit Rate / MRR).<br/>- Faithfulness metrics comparison proving reranking decreases hallucinations.<br/>- Latency breakdown figures showing CPU vs. GPU speeds. |
| **Chapter 6: Conclusion** | - Documenting how citation engines and user feedback loops make systems viable for enterprise use. |
