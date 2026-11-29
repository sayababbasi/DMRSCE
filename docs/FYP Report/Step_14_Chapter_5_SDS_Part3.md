## 5.4 Design Models

To rigorously formalize the software's execution logic and structural object hierarchies, this section provides detailed Unified Modeling Language (UML 2.5) diagrams. These models specifically visualize the Object-Oriented Development (OOD) methodologies implemented within the D-MRSCE FastAPI backend and Next.js frontend.

### 5.4.1 Activity Diagram
The Activity Diagram models the exact step-by-step operational flow executed by the system when an end-user submits a multimodal query against the localized knowledge base. It highlights the asynchronous parallel processing and mathematical vectorization required to achieve Retrieval-Augmented Generation.

```mermaid
stateDiagram-v2
    [*] --> User_Submits_Query: Enter Chat Prompt
    User_Submits_Query --> Validate_Session
    
    state Validate_Session {
        [*] --> Check_JWT
        Check_JWT --> Valid: Yes
        Check_JWT --> [*]: Invalid Token (Reject)
    }

    Validate_Session --> Extract_Session_Context: Valid JWT
    Extract_Session_Context --> Vectorize_Query: Route to Sentence-Transformers
    
    state Vectorize_Query {
        [*] --> Generate_Dense_Vector
        Generate_Dense_Vector --> 384_Dim_Float_Array
    }
    
    Vectorize_Query --> Query_Vector_Database
    
    state Query_Vector_Database {
        [*] --> Execute_Cosine_Similarity
        Execute_Cosine_Similarity --> Retrieve_Top_K_Chunks
    }
    
    Query_Vector_Database --> Context_Found_Check
    
    state Context_Found_Check <<choice>>
    Context_Found_Check --> Context_Summarizer_Engine : Similarity Score > Threshold
    Context_Found_Check --> Generate_Fallback_Response : Similarity Score < Threshold
    
    Generate_Fallback_Response --> Return_Response: "No relevant data found."
    
    state Context_Summarizer_Engine {
        [*] --> Build_RAG_Prompt
        Build_RAG_Prompt --> Execute_LLaMA_Inference
        Execute_LLaMA_Inference --> Synthesize_Answer
    }
    
    Context_Summarizer_Engine --> Return_Response
    Return_Response --> TTS_Trigger_Check
    
    state TTS_Trigger_Check <<choice>>
    TTS_Trigger_Check --> Audio_Synthesizer : User requests Audio
    TTS_Trigger_Check --> [*] : Text-only display
    
    state Audio_Synthesizer {
        [*] --> Process_MeloTTS
        Process_MeloTTS --> Stream_WAV_File
    }
    
    Audio_Synthesizer --> [*]: Play Audio in UI
```
<br>
<div align="center"><b>Figure 3: Activity Diagram mapping the Multimodal Query Operational Flow</b></div>
<br>

**Table 3: Activity Diagram Syntax Description**

| UML Element | Visual Representation | Description within D-MRSCE Context |
| :--- | :--- | :--- |
| **Initial Node** | Solid black circle `[*]` | Marks the absolute beginning of the query execution workflow. |
| **Activity / State** | Rounded rectangle | Represents a specific functional computation executed by the backend API (e.g., `Vectorize_Query`). |
| **Decision Node** | Diamond shape `<<choice>>` | Denotes conditional branching logic based on mathematical constraints (e.g., checking if the cosine similarity score meets the confidence threshold). |
| **Control Flow** | Solid arrow `-->` | Indicates the sequential direction of execution passing from one cognitive state to the next. |
| **Activity Final Node** | Bullseye circle `[*]` | Marks the successful termination of the workflow and the return of HTTP response data to the frontend. |

<br>

### 5.4.2 Class Diagram
The Class Diagram models the static structure of the primary Python Object-Oriented classes instantiated within the FastAPI backend. It details the precise encapsulation of data logic, showing how the `ChatController` acts as a facade, orchestrating the distinct AI sub-modules without tightly coupling them.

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
<br>
<div align="center"><b>Figure 4: Class Diagram showing Python/FastAPI Core Object Classes</b></div>
<br>

**Table 4: Class Diagram Syntax Description**

| UML Element | Visual Representation | Description within D-MRSCE Context |
| :--- | :--- | :--- |
| **Class Compartments** | 3-tier Rectangle | The top tier contains the Class Name (e.g., `VectorSearcher`). The middle contains stored attributes. The bottom contains executable methods/functions. |
| **Public Visibility** | Plus sign `+` | Indicates that the method is accessible from outside the class (e.g., the API router calling `handle_query_request`). |
| **Private Visibility** | Minus sign `-` | Indicates that the attribute is heavily encapsulated and restricted to internal class operations (e.g., the `qdrant_client` connection object). |
| **Directed Association** | Solid line with arrow `-->` | Indicates a structural dependency where the `ChatController` explicitly instantiates and "Uses" the associated AI sub-classes. |
| **Dependency** | Dashed line with arrow `..>` | Indicates a transient data-flow dependency where the output of one class (Vectors) is immediately passed as parameters to another class during runtime. |

<div style="page-break-after: always;"></div>
