# DMRSCE System Enhancement & Module Expansion Roadmap
**Deep Multimodal Retrieval Summarization and Chat Engine (DMRSCE)**

This roadmap outlines a series of comprehensive module expansions, architecture enhancements, and utility functions designed to transition the DMRSCE project from a high-quality Final Year Project (FYP) into a production-grade, state-of-the-art enterprise AI platform. 

---

## 📋 Table of Contents
1. [Current Architecture Context](#current-architecture-context)
2. [Module 1: Multi-Format Document Ingestion (Modality Expansion)](#module-1-multi-format-document-ingestion-modality-expansion)
3. [Module 2: Advanced RAG Optimization & Retrieval Engine Enhancements](#module-2-advanced-rag-optimization-retrieval-engine-enhancements)
4. [Module 3: Speech, Audio, and Voice Interaction Enhancements](#module-3-speech-audio-and-voice-interaction-enhancements)
5. [Module 4: Interactive Academic & Active Learning Tools (Study Aids)](#module-4-interactive-academic-active-learning-tools-study-aids)
6. [Module 5: Advanced Summarization & Structure Extraction](#module-5-advanced-summarization-structure-extraction)
7. [Module 6: Production Operations, Analytics & Evaluations](#module-6-production-operations-analytics-evaluations)
8. [Proposed Implementation File Structure Map](#proposed-implementation-file-structure-map)
9. [Sample Implementation Code Snippets](#sample-implementation-code-snippets)

---

## 🔍 Current Architecture Context
The DMRSCE codebase currently possesses a well-segregated, modern monorepo layout:
- **Frontend**: Next.js 15, React 19, Tailwind CSS, Framer Motion, and Zustand/Axios.
- **Backend**: FastAPI (Python), SQLAlchemy ORM with PostgreSQL, and Qdrant Vector DB.
- **Local Machine Learning**: CPU-optimized Llama-3.1-8B GGUF running via `llama-cpp-python`, `Sentence-Transformers` (`paraphrase-multilingual-MiniLM-L12-v2`) for embeddings, OpenAI Whisper (`tiny`/`base`) for ASR, and MeloTTS/VITS for text-to-speech.

The proposed modules are designed to integrate seamlessly into this existing structure without breaking any existing endpoints.

---

## 📂 Module 1: Multi-Format Document Ingestion (Modality Expansion)
Currently, DMRSCE parses **PDFs** (using `PyMuPDF`) and **YouTube Video Audio** (using `yt-dlp` and `Whisper`). To expand DMRSCE into a universal researcher assistant, it needs to ingest other text and multimedia formats.

### 1. Webpage & Article Scraping Ingestor
Allows researchers to paste an arbitrary blog post, newspaper article, or documentation site URL, clean the content, chunk it, and chat with it.
- **Technical Library**: `BeautifulSoup4` (for HTML parsing) or `playwright` (for JavaScript-heavy webpages), `html2text` (for converting layout to clean Markdown).
- **Core Functions**:
  - `scrape_webpage(url: str) -> dict`: Fetches the webpage content, sanitizes boilerplate navigation menus, headers, and footers, and extracts metadata (title, author, publish date).
  - `process_scraped_content(content_dict: dict, user_id: int, db: Session) -> WebpageDocument`: Persists webpage metadata in PostgreSQL, chunks the cleaned markdown text, computes embeddings using `Sentence-Transformers`, and inserts them into a Qdrant collection (`webpage_transcripts`).

### 2. Microsoft Office & EBook Parsers
Allows users to upload PowerPoint slides (`.pptx`), Word documents (`.docx`), and standard EPUB books (`.epub`).
- **Technical Library**: `python-docx` for Word, `python-pptx` for PowerPoint, `ebooklib` for EPUB.
- **Core Functions**:
  - `parse_docx(file_path: Path) -> str`: Extracts raw paragraphs, tables, and bullet points.
  - `parse_pptx(file_path: Path) -> List[Dict[str, Any]]`: Iterates through slides, extracting slide titles, bullet points, text boxes, and slide notes (often containing key explanations).
  - `parse_epub(file_path: Path) -> List[Dict[str, Any]]`: Parses EPUB chapters, skipping styling elements.

> [!NOTE]
> PowerPoint parsing is highly valuable for university lecture notes, slides, and academic presentations. Capturing both the slide content and slide notes guarantees high-quality retrieval contexts.

---

## ⚡ Module 2: Advanced RAG Optimization & Retrieval Engine Enhancements
The current RAG pipeline uses dense vector retrieval, query expansion, heuristic scoring, and MMR diversity. To improve context precision and answer relevance, we can implement three state-of-the-art RAG patterns:

```mermaid
graph TD
    UserQuery[User Query] --> QueryRewrite[Query Rewriting / HyDE]
    QueryRewrite -->|Sparse Query| BM25[BM25 Sparse Retrieval]
    QueryRewrite -->|Dense Vector| QdrantDense[Qdrant Dense Vector Retrieval]
    BM25 --> HybridMerge[Reciprocal Rank Fusion - RRF]
    QdrantDense --> HybridMerge
    HybridMerge --> CrossEncoder[Cross-Encoder Neural Reranking]
    CrossEncoder --> ContextCompress[Context Compression / LLM Lingua]
    ContextCompress --> LLM[Llama-3.1 LLM Generation]
```

### 1. Hybrid Search (Dense + Sparse)
Dense vector search finds conceptual similarity but struggle with specific alphanumeric strings, codes, serial numbers, or rare technical terms. Combining Qdrant dense vector search with sparse text search (BM25) provides the best of both worlds.
- **Technical Library**: Qdrant's sparse vector indexing features or a local `Rank_BM25` library in python.
- **Core Functions**:
  - `get_sparse_embedding(text: str) -> Dict[int, float]`: Tokenizes text and builds a sparse frequency vector.
  - `hybrid_retrieval(query: str, collection_name: str, top_k: int = 10) -> List[Dict]`: Executes a dual-query in Qdrant (dense similarity + sparse keyword matching) and merges results using Reciprocal Rank Fusion (RRF).

### 2. Neural Reranking (Cross-Encoder)
The bi-encoder (`Sentence-Transformers`) computes embeddings for questions and chunks independently, enabling high-speed retrieval. A **Cross-Encoder** evaluates the query and chunk *together*, capturing deep semantic attention which is far more accurate for ranking.
- **Technical Library**: HuggingFace `transformers` with a lightweight model (e.g., `BAAI/bge-reranker-base` or `cross-encoder/ms-marco-MiniLM-L-6-v2`).
- **Core Functions**:
  - `neural_rerank(query: str, retrieved_chunks: List[Dict], top_n: int = 5) -> List[Dict]`: Takes the top 15-20 chunks from hybrid search, scores them with the Cross-Encoder, and returns the top `top_n` most relevant chunks.

### 3. Multi-Document/Collection-Wide RAG
Currently, user queries are limited to a single PDF or YouTube video. This enhancement lets users group items into "Workspaces" (e.g. "Term Paper 1", "Deep Learning Class") and query the entire collection.
- **Core Functions**:
  - `create_workspace(user_id: int, name: str, db: Session) -> Workspace`: Creates a collection boundary.
  - `query_workspace(workspace_id: int, query: str, db: Session) -> List[Dict]`: Searches across multiple document indices using Qdrant filters (`Filter(must=[FieldCondition(key="workspace_id", match=MatchValue(value=workspace_id))])`).

---

## 🎙️ Module 3: Speech, Audio, and Voice Interaction Enhancements
DMRSCE already features local Whisper transcription and MeloTTS synthesis. We can unify these capabilities to create a fluid audio experience.

### 1. Interactive Voice Chat (Voice-to-Voice Loop)
Allows users to speak their questions to the document/video and receive a spoken reply in real-time, operating like a private local voice assistant (similar to Siri or ChatGPT Advanced Voice, but running offline).
- **Technical Implementation**: WebSockets connection between React frontend and FastAPI backend.
- **Core Functions**:
  - WebSocket Route `/api/ws/voice_chat`:
    1. Receives streaming PCM audio bytes from the client.
    2. Transcribes audio chunks using Whisper.
    3. Runs the transcription through the RAG context pipeline.
    4. Passes the context to the local Llama-3.1 engine to stream a text response.
    5. Converts text blocks to audio using MeloTTS and streams the audio buffer back over the WebSocket.

### 2. Podcast Mode (Summary Dialogue Generator)
Converts a dry text summary into an interactive, engaging audio podcast script featuring two AI hosts (e.g. Host A: "Sarah", Host B: "Alex") conversing about the document.
- **Core Functions**:
  - `generate_podcast_script(summary_text: str) -> List[Dict[str, str]]`: Instructs Llama-3.1 to generate a conversational dialogue (e.g., `[{"speaker": "host_a", "text": "Hey Alex, did you read this new paper?"}, {"speaker": "host_b", "text": "Yeah Sarah, it's fascinating!"}]`).
  - `synthesize_podcast(dialogue: List[Dict[str, str]]) -> Path`: Iterates through dialogue segments, synthesizing speech with MeloTTS (Host A uses speaker index 0, Host B uses speaker index 1), and concatenates the resulting WAV buffers into a single audio output file.

### 3. Speaker Diarization
Splits a YouTube transcript or audio file by speaker (e.g., Speaker 1, Speaker 2), making interviews, debates, or multi-speaker lectures much easier to read and query.
- **Technical Library**: `pyannote.audio` or a lightweight speaker clustering algorithm based on audio embeddings.
- **Core Functions**:
  - `diarize_audio(audio_path: Path) -> List[Dict[str, Any]]`: Detects voice activity and clusters audio segments by speaker ID.
  - `merge_asr_and_diarization(transcript_segments: List, speaker_segments: List) -> List`: Maps Whisper transcribed text segments to speaker labels based on timestamps.

---

## 🎓 Module 4: Interactive Academic & Active Learning Tools (Study Aids)
For an Final Year Project, adding pedagogical features demonstrates clear real-world utility. These features turn DMRSCE into an active study environment.

### 1. Active Recall Flashcard Generator
Extracts key concepts, dates, formulas, and terminology from the ingested file, generating double-sided flashcards.
- **Core Functions**:
  - `generate_flashcards(document_id: int, count: int = 10, db: Session) -> List[Flashcard]`: Retrieves document summary, feeds it to Llama-3.1, and requests structured JSON:
    ```json
    [
      {"front": "What is the primary contribution of the ResNet architecture?", "back": "The introduction of skip connections (residual learning) to train deep neural networks without gradient degradation."}
    ]
    ```
  - Saves flashcards to a new `flashcards` table linked to the user and document.

### 2. Automated MCQ Quiz Generator
Generates Multiple Choice Questions with options and detailed explanations, allowing students to self-test after reviewing a document or watching a video.
- **Core Functions**:
  - `generate_quiz(document_id: int, count: int = 5, difficulty: str = "medium") -> List[Dict]`: Asks Llama-3.1 to construct multiple-choice questions with 4 options, a correct answer index, and an explanation.
  - `evaluate_quiz_answers(quiz_id: int, user_answers: Dict[int, int]) -> Dict`: Grades the quiz, logs scores, and stores performance stats.

### 3. Visual Concept/Mind Map Generator
Builds a hierarchical relationship graph of the document's contents and visualizes it as a node-link diagram.
- **Technical Library**: Next.js: `reactflow` or `cytoscape.js`. Backend: NetworkX or Llama-3.1 structuring.
- **Core Functions**:
  - `extract_concept_graph(document_text: str) -> Dict[str, List]`: Extracts nodes (key entities/topics) and edges (relations, e.g. "Transformer -> contains -> Self-Attention").
  - Returns a clean JSON representation: `{ "nodes": [{"id": "1", "label": "Transformer"}], "edges": [{"source": "1", "target": "2", "label": "uses"}] }` for the frontend to render interactively.

---

## 📝 Module 5: Advanced Summarization & Structure Extraction
The current summarize route (`/summarize/generate`) supports basic text length requests. We can provide richer, structure-aware formats.

### 1. Meeting Minutes & Action Item Extractor
Designed specifically for meetings, webinars, and group discussion transcripts.
- **Core Functions**:
  - `extract_meeting_metadata(transcript: str) -> Dict`: Extracts meeting date, list of participants mentioned, decisions reached, and explicit action items mapped to assignees (e.g. "John to fix DB connection pool by Friday").

### 2. Multi-Lingual Translation & Summary Pipeline
Allows a user to upload a document in one language (e.g., German) and receive a structured summary and chat capability in another language (e.g., English).
- **Core Functions**:
  - `translate_text(text: str, target_lang: str) -> str`: Uses a local translation model (like `facebook/m2m100_418M`) or prompting to translate queries and contexts.

---

## 📈 Module 6: Production Operations, Analytics & Evaluations
Features to evaluate, debug, and monitor the performance of your system.

### 1. RAG Evaluation Hub (Ragas Metrics)
Exposes metrics showing how well the retrieval and generation components are working, which is extremely useful for academic thesis writing.
- **Core Metrics**:
  - **Faithfulness**: Is the answer derived *only* from the context? (Hallucination detection).
  - **Answer Relevance**: Does the answer directly address the user's question?
  - **Context Recall**: Did the retrieval system fetch all necessary information?
- **Core Functions**:
  - `evaluate_rag_response(query: str, context: str, answer: str) -> Dict[str, float]`: Uses Llama-3.1 as an evaluator LLM to grade these three dimensions from 0.0 to 1.0.

### 2. Dynamic Performance & VRAM/GPU Analytics
Monitors and visualizes physical computer resource usages during model inference.
- **Core Functions**:
  - `get_system_load() -> Dict`: Checks CPU utilization, RAM usage, NVIDIA GPU utilization (via `pynvml`), VRAM usage, and average model inference speed (tokens/sec).

---

## 🗺️ Proposed Implementation File Structure Map
To implement the modules above, the following new files can be added to the project:

```
D-MRSCE/
├── backend/
│   └── app/
│       ├── api/
│       │   ├── web_parser.py          # [NEW] Endpoints for Webpage crawling & ingestion
│       │   ├── quiz.py                # [NEW] Endpoints for quiz and flashcard games
│       │   ├── websocket_voice.py     # [NEW] WebSocket controller for streaming voice chat
│       │   └── workspace.py           # [NEW] Endpoints to manage document folders/workspaces
│       │
│       ├── db/
│       │   └── crud_workspace.py      # [NEW] Database operations for workspaces and items
│       │
│       ├── ml/
│       │   ├── rag/
│       │   │   ├── hybrid_search.py   # [NEW] Code merging Dense & Sparse search
│       │   │   ├── cross_reranker.py  # [NEW] Neural cross-encoder module
│       │   │   └── evaluator.py       # [NEW] RAG system evaluation module (Ragas logic)
│       │   │
│       │   ├── speech/
│       │   │   └── podcast_engine.py  # [NEW] Multi-speaker speech generator
│       │   │
│       │   └── utils/
│       │       ├── web_scraper.py     # [NEW] Scraping / Clean HTML logic
│       │       └── doc_parsers.py     # [NEW] .docx, .pptx, and .epub parsers
│
├── frontend/
│   └── app/
│       └── dashboard/
│           ├── workspaces/            # [NEW] Page layout for managing multi-doc spaces
│           ├── quiz/                  # [NEW] Interactive dashboard view for quiz mode
│           ├── flashcards/            # [NEW] Flip-card CSS layout and study session logic
│           └── mindmap/               # [NEW] Interactive ReactFlow diagram component
```

---

## 💻 Sample Implementation Code Snippets

Here are code templates showing how these modules can be integrated directly into your existing FastAPI framework:

### 1. Neural Cross-Encoder Reranking
Add a new class to `backend/app/ml/rag/cross_reranker.py` to refine vector results:

```python
# backend/app/ml/rag/cross_reranker.py
import torch
from sentence_transformers import CrossEncoder
from app.core.config import get_settings
from app.core.utils import get_logger

settings = get_settings()
logger = get_logger(__name__)

class NeuralReranker:
    def __init__(self, model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"):
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        try:
            # Loads model locally from models directory or downloads it once
            model_dir = settings.MODELS_DIR / "reranker"
            model_dir.mkdir(parents=True, exist_ok=True)
            self.model = CrossEncoder(model_name, device=self.device, max_length=512)
            logger.info(f"Loaded Cross-Encoder model: {model_name} on {self.device}")
        except Exception as e:
            logger.error(f"Failed to load cross-encoder, falling back: {e}")
            self.model = None

    def rerank(self, query: str, chunks: list[dict], top_k: int = 5) -> list[dict]:
        """
        Reranks retrieved chunks using a cross-encoder model.
        Inputs:
            query (str): The user's search query.
            chunks (list[dict]): Raw list of chunks returned from Qdrant vector database.
        """
        if not self.model or not chunks:
            return chunks[:top_k]

        # Prepare question-context pairs
        pairs = [[query, chunk.get("text", "")] for chunk in chunks]
        
        # Predict similarity scores
        scores = self.model.predict(pairs)
        
        # Assign new score back to chunk metadata
        for idx, score in enumerate(scores):
            chunks[idx]["cross_score"] = float(score)
            
        # Re-sort chunks based on neural score
        reranked = sorted(chunks, key=lambda x: x["cross_score"], reverse=True)
        return reranked[:top_k]
```

### 2. Interactive Study Quiz Generator
Create an endpoint in `backend/app/api/quiz.py` that utilizes Llama-3.1 to generate JSON schemas:

```python
# backend/app/api/quiz.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List
import json

from app.db.postgres import get_db
from app.db.models import PDFDocument
from app.ml.llm.llama_runner import get_llama_runner  # Assuming LlamaRunner is initialized

router = APIRouter(prefix="/api/quiz", tags=["quiz"])

class QuizQuestion(BaseModel):
    question: str
    options: List[str]
    correct_idx: int
    explanation: str

class QuizResponse(BaseModel):
    document_id: int
    questions: List[QuizQuestion]

@router.post("/generate/{document_id}", response_model=QuizResponse)
async def generate_quiz(document_id: int, num_questions: int = 5, db: Session = Depends(get_db)):
    # 1. Fetch document chunks
    doc = db.query(PDFDocument).filter(PDFDocument.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
        
    # Combine first few chunks or text content for generation
    # Alternatively, parse the summary
    text_content = ""
    for chunk in doc.chunks[:5]:
        text_content += chunk.text + "\n"
        
    # 2. Formulate prompt forcing JSON schema output
    prompt = f"""
    You are an expert educator. Based on the following document text, generate a quiz of {num_questions} multiple choice questions.
    Return ONLY a raw JSON array matching this format (no conversational wrapping, no markdown ```json formatting):
    [
      {{
        "question": "Question text?",
        "options": ["Option A", "Option B", "Option C", "Option D"],
        "correct_idx": 0,
        "explanation": "Why Option A is correct."
      }}
    ]

    Text:
    {text_content}
    """
    
    # 3. Request LLM Inference
    try:
        runner = get_llama_runner()
        raw_output = runner.generate(prompt, max_tokens=1524)
        
        # Clean any accidental markdown codeblock wrappers
        raw_output = raw_output.replace("```json", "").replace("```", "").strip()
        quiz_data = json.loads(raw_output)
        
        return QuizResponse(document_id=document_id, questions=quiz_data)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate quiz: {str(e)}")
```

### 3. Database Schema Extensions
Update `backend/app/db/models.py` to persist these new relations:

```python
# Add to backend/app/db/models.py

class Workspace(Base):
    """Container grouping multiple PDFs and Videos together"""
    __tablename__ = "workspaces"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    pdfs = relationship("PDFDocument", backref="workspace")
    videos = relationship("YouTubeVideo", backref="workspace")


class StudyFlashcard(Base):
    """Generated Flashcards for Active Recall"""
    __tablename__ = "study_flashcards"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    pdf_id = Column(Integer, ForeignKey("pdf_documents.id"), nullable=True)
    video_id = Column(Integer, ForeignKey("youtube_videos.id"), nullable=True)
    
    front_text = Column(Text, nullable=False)
    back_text = Column(Text, nullable=False)
    box_level = Column(Integer, default=1)  # Leitner system box level for spaced repetition
    next_review = Column(DateTime(timezone=True), server_default=func.now())
    created_at = Column(DateTime(timezone=True), server_default=func.now())
```

---

## 🏁 Summary of Final Year Project (FYP) Presentation Value
Implementing these features elevates your Final Year Project's evaluation score by showcasing:
1. **Practical AI Innovations**: Real-time Offline Voice Chat loop shows visual and technical mastery during live examiner presentations.
2. **Academic Rigor**: Ragas RAG Evaluator & GPU/VRAM Dashboard provides quantitative metrics to justify embedding models, reranking strategies, and chunk sizes in your final report.
3. **Product Competitiveness**: Shifting from simple single-file searches to Collaborative Workspaces, Flashcards, and Concept Maps proves this is a fully thought-out web software product, not just a bare wrapper around Llama-cpp.
