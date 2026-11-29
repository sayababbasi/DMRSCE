# Figure 4.5: Level 1 Data Flow Diagram of the Deep Multimodal Retrieval Summarization Chat Engine (D-MRSCE)

Diagram 0 (Level 1 Data Flow Diagram) explodes the single master process established in the Context Diagram into the system's primary architectural sub-processes. Adhering to the functional constraints mapped in the Software Requirements Specification, it reveals the internal flow of multimodal data as it transforms from raw ingestion into structured vector spaces, culminating in generative AI outputs.

## Level 1 Data Flow Diagram Model

```mermaid
flowchart TD
    %% Styling
    classDef entity fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,shape:rect;
    classDef process fill:#fff3e0,stroke:#d35400,stroke-width:2px,shape:circle;
    classDef datastore fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,shape:rect,border-left:none,border-right:none;

    %% Entities
    E1[End-User]:::entity
    E2[YouTube Servers]:::entity

    %% Processes
    P1((1.0<br>Ingest<br>Media)):::process
    P2((2.0<br>Vectorize<br>Data)):::process
    P3((3.0<br>Process<br>Query)):::process
    P4((4.0<br>Synthesize<br>Answer)):::process

    %% Data Stores
    D1[(D1: PostgreSQL Session DB)]:::datastore
    D2[(D2: Qdrant Vector Store)]:::datastore

    %% Flows
    E1 -->|PDF / URL| P1
    P1 -->|Request Video| E2
    E2 -->|Raw Audio| P1
    
    P1 -->|Sanitized Raw Text| P2
    P2 -->|Float Embeddings + Metadata| D2
    
    E1 -->|Query Text| P3
    P3 -->|Vectorized Query| D2
    D2 -->|Top-K Retrieved Context Chunks| P3
    P3 -->|Query + Contextual Payload| P4
    
    P4 -->|Generated Markdown| E1
    P4 -->|Audio Summary| E1
    
    E1 -->|Auth Credentials| D1
    D1 -->|Validate JWT| P3
```

## Detailed Data Flow Instructions

Based precisely on the functional mapping in Chapter 4, the internal core processes mathematically mutate and route data across the pipeline to satisfy the core Multimodal processing requirements:

1. **Process 1.0 (Ingest Media)**
   - Acts as the primary multimodal entry point. Receives raw `PDF` files or `URL` strings directly from the `End-User`.
   - Satisfies the Audio-Visual requirement by resolving remote media via `Request Video` commands sent to external `YouTube Servers` to receive `Raw Audio`.
   - Extracts and sanitizes the contents, transmitting a unified `Sanitized Raw Text` stream deeper into the system.

2. **Process 2.0 (Vectorize Data)**
   - Receives the sanitized text arrays and computes dense mathematical sentence embeddings.
   - Satisfies the indexing constraint by persisting the resulting `Float Embeddings + Metadata` safely into `Data Store D2` (Qdrant Vector Store).

3. **Process 3.0 (Process Query)**
   - Activated when the `End-User` submits a conversational `Query Text`.
   - Checks against `Data Store D1` (PostgreSQL Session DB) to safely validate authorization credentials.
   - Mathematically converts the natural query into a `Vectorized Query` to execute sub-second cosine-similarity searches against `D2`.
   - Satisfies the Retrieval mechanism by isolating the `Top-K Retrieved Context Chunks` and forwarding them as a rigid `Contextual Payload`.

4. **Process 4.0 (Synthesize Answer)**
   - Accepts the context and query payload.
   - Executes the localized Generative LLM logic to satisfy the Chat Interaction requirement.
   - Outputs factual `Generated Markdown` text directly to the UI.
   - If triggered, utilizes local TTS arrays to simultaneously stream an `Audio Summary` back to the `End-User`.
