### 5.2.1 Architectural Design
The overarching architectural design of the D-MRSCE system is engineered to manage the flow of highly complex, unstructured data through a series of deterministic transformations. To achieve sub-second retrieval latency and hallucination-free generation while processing dense PDFs and YouTube videos, the system is structurally decomposed into specific operational layers.

#### 5.2.1.1 High-Level Structural Decomposition
The system's macro-architecture is driven by a sequential data pipeline. Raw user input (a file or a URL) is systematically passed through discrete subsystems. Each subsystem is entirely responsible for a single cognitive or mathematical transformation: extraction, transcription, vectorization, retrieval, or generation.

**Figure 1** provides a formal Box-and-Line Diagram mapping the fundamental application components and their structural dependencies within the D-MRSCE ecosystem.

```mermaid
graph TD
    %% Styling
    classDef input fill:#f9f9f9,stroke:#333,stroke-width:2px;
    classDef ingestion fill:#e1f5fe,stroke:#2b82cb,stroke-width:2px;
    classDef indexing fill:#fff3e0,stroke:#e67e22,stroke-width:2px;
    classDef engine fill:#e8f5e9,stroke:#d35400,stroke-width:2px;
    classDef ui fill:#f3e5f5,stroke:#27ae60,stroke-width:2px;

    %% Nodes
    A[User Input: PDF File / YouTube URL]:::input
    
    subgraph Multimodal Ingestion Pipeline
        B[Document Parser: PyMuPDF]:::ingestion
        C[Media Downloader: yt-dlp]:::ingestion
        D[ASR Engine: OpenAI Whisper]:::ingestion
    end

    subgraph Vector Indexing Subsystem
        E[Semantic Chunker]:::indexing
        F[Embedding Model: Sentence-Transformers]:::indexing
        G[(Qdrant Vector Database)]:::indexing
    end

    subgraph Context Summarizer Engine
        H[Cosine-Similarity Matcher]:::engine
        I[Context-Bounded Prompt Builder]:::engine
        J[Generative LLM: LLaMA 3.1]:::engine
        K[Audio Synthesizer: MeloTTS]:::engine
    end

    L[LLM Chat Interface: Next.js UI]:::ui

    %% Edges
    A -->|Upload PDF| B
    A -->|Paste URL| C
    C -->|Extract Audio| D
    
    B -->|Raw Text| E
    D -->|Text Transcript| E
    
    E -->|Text Chunks| F
    F -->|High-Dimensional Vectors| G
    
    L -->|Natural Language Query| H
    G <-->|Fetch Top-K Chunks| H
    H -->|Inject Relevant Context| I
    I -->|Structured Prompt| J
    J -->|Text Summary / Answer| L
    J -->|Forward for Audio| K
    K -->|Synthesized .wav output| L
```
<br>
<div align="center"><b>Figure 1: Box-and-Line Diagram mapped to D-MRSCE Core Application Components</b></div>
<br><br>

#### 5.2.1.2 Multi-Tiered Architecture Pattern
To ensure scalability, maintainability, and strict adherence to the Separation of Concerns (SoC) principle, the D-MRSCE codebase is fundamentally segregated into a multi-tiered architecture. This prevents UI-rendering logic from blocking heavy neural-network computations.

**Figure 2** displays the detailed, multi-tiered layout, explicitly separating the interaction layer, the processing API, the raw compute inference engine, and the core data persistence layer.

```mermaid
graph TB
    %% Styling
    classDef frontend fill:#e1bee7,stroke:#8e44ad,stroke-width:2px;
    classDef backend fill:#bbdefb,stroke:#2980b9,stroke-width:2px;
    classDef inference fill:#ffe0b2,stroke:#f39c12,stroke-width:2px;
    classDef database fill:#c8e6c9,stroke:#27ae60,stroke-width:2px;

    subgraph Interaction Layer [Interaction Layer]
        UI1[Next.js SPA]:::frontend
        UI2[Zustand State Management]:::frontend
        UI3[Tailwind Component Library]:::frontend
        UI1 <--> UI2
        UI1 --> UI3
    end

    subgraph Processing Layer [Backend Orchestration Layer]
        API1[FastAPI REST API]:::backend
        API2[Async Task Queue]:::backend
        API3[Data Validators: Pydantic]:::backend
        API4[Extraction Modules: PyMuPDF / yt-dlp]:::backend
        
        API1 <--> API3
        API1 --> API2
        API2 --> API4
    end

    subgraph Inference Layer [Local AI Compute Engine]
        AI1[llama.cpp Runtime]:::inference
        AI2[LLaMA 3.1 8B Model]:::inference
        AI3[Whisper ASR Model]:::inference
        AI4[Sentence-Transformers]:::inference
        
        AI1 --> AI2
    end

    subgraph Data Layer [Data Persistence Layer]
        DB1[(PostgreSQL)]:::database
        DB2[(Qdrant Vector Store)]:::database
        DB3[SQLAlchemy ORM]:::database
        
        DB3 <--> DB1
    end

    %% Cross-Layer Edges
    Interaction Layer <==>|HTTP / JSON Payloads| Processing Layer
    Processing Layer ==>|GPU/CPU Tensor Execution| Inference Layer
    Processing Layer <==>|Query & Insert| Data Layer
    API4 ==>|Raw Audio| AI3
    API4 ==>|Raw Text| AI4
    API1 <==>|Object Mapping| DB3
    AI4 ==>|Float Embeddings| DB2
```
<br>
<div align="center"><b>Figure 2: Architecture Pattern Diagram displaying Multi-Tiered Layout</b></div>
<br><br>

This multi-tiered architectural pattern guarantees that the generative inference tasks executed by LLaMA 3.1 do not bottleneck the FastAPI asynchronous event loop. By pushing heavy compute down to the Inference Layer, the Processing Layer remains highly responsive to incoming HTTP requests from the Interaction Layer.

<div style="page-break-after: always;"></div>
