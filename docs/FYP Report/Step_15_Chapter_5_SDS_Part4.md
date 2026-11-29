### 5.4.3 Sequence Diagram
The Sequence Diagram models the dynamic, time-based interactions between the primary architectural components during a live Retrieval-Augmented Generation (RAG) query execution. It explicitly maps the synchronous and asynchronous messages passed across the network and system boundaries, illustrating the lifecycle of an HTTP request from initiation to completion.

```mermaid
sequenceDiagram
    autonumber
    
    actor User as End-User
    participant UI as Next.js Frontend
    participant API as FastAPI Backend
    participant VDB as Qdrant VectorDB
    participant LLM as LLaMA 3.1 Service

    User->>UI: Submits text query (e.g., "Summarize findings")
    activate UI
    
    UI->>API: POST /api/chat {query, session_id}
    activate API
    
    API->>API: Generate Query Embedding (SentenceTransformers)
    
    API->>VDB: gRPC/REST: Search(Query Vector, Top-K=5)
    activate VDB
    VDB-->>API: Return [List of Document Chunks + Scores]
    deactivate VDB
    
    alt Cosine Similarity > Threshold
        API->>API: Construct Context-Bounded Prompt Template
        API->>LLM: Execute Generation (Prompt)
        activate LLM
        LLM-->>API: Stream output tokens (Synthesized Answer)
        deactivate LLM
    else No Matching Context Found
        API->>API: Construct Fallback Rejection Prompt
    end
    
    API-->>UI: Return JSON Response {answer_text, sources}
    deactivate API
    
    UI-->>User: Render formatted Markdown response
    deactivate UI
```
<br>
<div align="center"><b>Figure B-3: Sequence Diagram mapping Cross-Component Execution Lifelines</b></div>
<br>

**Table B-3: Sequence Diagram Syntax Description**

| UML Element | Visual Representation | Description within D-MRSCE Context |
| :--- | :--- | :--- |
| **Participant Lifeline** | Vertical dashed line under boxes | Represents the lifespan of a specific system component (e.g., the FastAPI Backend) during the interaction sequence. |
| **Activation Box** | Thin vertical rectangle | Denotes the period during which a component is actively processing data or awaiting a response block. |
| **Synchronous Message** | Solid line with solid arrowhead `->>` | Indicates a blocking call where the sender waits for the receiver to process the message (e.g., the UI waiting for the API). |
| **Return Message** | Dashed line with open arrowhead `-->>` | Indicates the return of data back to the caller (e.g., Qdrant returning Top-K vectors). |
| **Alternative Frame (alt)** | Bounding box with condition | Represents conditional "if-else" branching logic during the execution timeline (e.g., handling low similarity scores). |

<br><br>

### 5.4.4 Behavioral State Machine Diagram
The Behavioral State Machine Diagram models the comprehensive lifecycle of a multimodal processing request. Unlike activity flow, this model focuses on the internal transition of the system from an idle state through complex cognitive processing, highlighting the specific triggers that transition the system between ingestion, searching, and generative states.

```mermaid
stateDiagram-v2
    [*] --> Idle: System Initialization Complete
    
    Idle --> Ingesting_Media: User Uploads File / URL
    
    state Ingesting_Media {
        [*] --> PDF_Parsing: PDF Detected
        [*] --> Audio_Extraction: YouTube URL Detected
        Audio_Extraction --> Whisper_Transcription
        Whisper_Transcription --> [*]
        PDF_Parsing --> [*]
    }
    
    Ingesting_Media --> Chunking_and_Vectorizing: Raw Text Extraction Complete
    
    state Chunking_and_Vectorizing {
        [*] --> Token_Splitting
        Token_Splitting --> Generate_Embeddings
        Generate_Embeddings --> Push_to_Qdrant
    }
    
    Chunking_and_Vectorizing --> Awaiting_Query: Indexing Successful
    
    Awaiting_Query --> Searching_Vector_Space: Natural Language Query Received
    Searching_Vector_Space --> Generating_Response: Relevant Context Retrieved
    
    state Generating_Response {
        [*] --> LLaMA_Inference
        LLaMA_Inference --> Synthesize_Text
    }
    
    Generating_Response --> Awaiting_Query: Standard Chat Completed
    Generating_Response --> Audio_Synthesis: User Selects TTS
    
    Audio_Synthesis --> Awaiting_Query: MeloTTS WAV File Streamed
    
    %% Error Handling
    Ingesting_Media --> Error_State: Unsupported Format / Broken URL
    Chunking_and_Vectorizing --> Error_State: VRAM OOM Exception
    Searching_Vector_Space --> Error_State: Database Connection Timeout
    
    Error_State --> Idle: Reset / Rollback Transaction
```
<br>
<div align="center"><b>Figure B-4: Behavioral State Machine Diagram tracking the Processing Lifecycle</b></div>
<br>

**Table B-4: Behavioral State Machine Diagram Syntax Description**

| UML Element | Visual Representation | Description within D-MRSCE Context |
| :--- | :--- | :--- |
| **Initial State** | Solid black circle `[*] ` | The starting point of the system's runtime loop before any user interaction occurs. |
| **State** | Rounded rectangle | A condition during which the software is satisfying a specific requirement or executing a prolonged compute task (e.g., `Chunking_and_Vectorizing`). |
| **Composite State** | Large box containing sub-states | A complex parent state that encompasses multiple granular internal behaviors (e.g., `Ingesting_Media` splitting into `PDF_Parsing` or `Audio_Extraction`). |
| **State Transition** | Solid line with open arrowhead `-->` | Movement from one state to another triggered by an event (e.g., Raw Text Extraction triggers Chunking). |
| **Error / Reset State** | Fallback transitions | Represents the system's capability to intercept fatal exceptions (like GPU OOM errors) and safely return to the `Idle` state without crashing. |

<div style="page-break-after: always;"></div>
