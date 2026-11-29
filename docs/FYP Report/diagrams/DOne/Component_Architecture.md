# Figure 5.6: Component Architecture of the Deep Multimodal Retrieval Summarization Chat Engine (D-MRSCE)

The Component Architecture (modeled formally via the UML Class Diagram) details the static structure and internal object-oriented design of the primary modules instantiated within the FastAPI backend. It illustrates the strict encapsulation of data logic and visualizes how the core controller acts as a unified facade, orchestrating distinct AI sub-modules without tightly coupling them together.

## Component Architecture Model (Class / Component Dependencies)

```mermaid
classDiagram
    %% Core Controller
    class ChatController {
        -session_id: str
        -db_session: Session
        +handle_query_request(req: QueryRequest) Response
        +fetch_chat_history() List
    }

    %% Ingestion Module
    class DocumentIngestor {
        -upload_dir: str
        +extract_pdf_text(file: bytes) str
        +download_youtube_audio(url: str) str
        -sanitize_text_stream(raw_text: str) str
    }

    %% AI Embedding Module
    class EmbeddingGenerator {
        -model_name: str
        -device: str
        -transformer_instance: object
        +chunk_document(text: str, chunk_size: int) list[str]
        +generate_embeddings(text_chunks: list[str]) list[float]
    }

    %% Database Module
    class VectorSearcher {
        -qdrant_client: object
        -collection_name: str
        +insert_vectors(vectors: list, payloads: list[dict]) bool
        +search(query_vector: list[float], top_k: int) list[dict]
    }

    %% Generation Module
    class ResponseSummarizer {
        -llama_context_size: int
        -llm_pipeline: object
        +construct_rag_prompt(query: str, context: list[dict]) str
        +generate_answer(prompt: str) str
    }

    %% Dependencies
    ChatController --> DocumentIngestor : Uses
    ChatController --> EmbeddingGenerator : Uses
    ChatController --> VectorSearcher : Uses
    ChatController --> ResponseSummarizer : Uses
    
    DocumentIngestor ..> EmbeddingGenerator : Passes Raw Text
    EmbeddingGenerator ..> VectorSearcher : Passes Vectors
    VectorSearcher ..> ResponseSummarizer : Passes Context Dictionaries
```

## Detailed Component Logic Instructions

Based strictly on the System Design Specification, the internal processing components interact through the following structural encapsulation rules:

1. **`ChatController` (Core Orchestrator Component)**
   - Acts as the primary application facade exposed to the API routing layer.
   - Responsible for managing the user's `session_id` and database state context.
   - It instantiates and "Uses" all the associated AI sub-classes below it, coordinating the end-to-end data flow sequentially during the `handle_query_request` lifecycle.

2. **`DocumentIngestor` (Ingestion Component)**
   - Encapsulates all logic for external media parsing and text extraction.
   - Handles localized PDF extraction via PyMuPDF (`extract_pdf_text`) and remote media downloads via yt-dlp (`download_youtube_audio`).
   - Sanitizes the extracted strings using heavily restricted internal functions (`sanitize_text_stream`).
   - Passes the cleaned raw text forward as a transient data-flow parameter to the `EmbeddingGenerator`.

3. **`EmbeddingGenerator` (Vectorization Component)**
   - Handles the mathematical structuring of text (`chunk_document`).
   - Manages the local `Sentence-Transformers` instance to transform textual chunks into dense vectors (`generate_embeddings`).
   - Outputs the resulting float lists, which are passed directly down the pipeline.

4. **`VectorSearcher` (Database Interface Component)**
   - Safely encapsulates the active connection securely connecting to the Qdrant Vector Store (`qdrant_client`).
   - Exposes public methods to insert newly generated vectors (`insert_vectors`) and execute cosine similarity checks (`search`) against the collection.
   - Passes the retrieved top-K contextual dictionaries directly into the memory space of the generative module.

5. **`ResponseSummarizer` (LLM Generative Component)**
   - Maintains the active local reference to the LLaMA 3.1 neural network processing pipeline.
   - Responsible for securely combining the user query and the retrieved contextual dictionaries into a formatted template (`construct_rag_prompt`).
   - Executes the final answer generation inference (`generate_answer`), completely isolated from any database connection logic.
