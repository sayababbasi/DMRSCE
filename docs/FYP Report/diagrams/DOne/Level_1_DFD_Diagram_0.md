# Figure 5.14: Level 1 Data Flow Diagram (Diagram 0) of D-MRSCE

Diagram 0 (Level 1 DFD) explodes the single master process from the Context Diagram into the system's primary architectural sub-processes. Adhering mathematically to the Gane and Sarson conventions, it reveals the internal flow of multimodal data as it is transformed from raw ingestion into high-dimensional vectors, and finally into generative AI outputs. It also introduces the persistent Data Stores that manage state between these processes.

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

Based strictly on the System Design Specification, the internal core processes mutate and route the data through the pipeline as follows:

1. **Process 1.0 (Ingest Media)**
   - Acts as the primary multimodal entry point. Receives raw `PDF` files or `URL` strings from the `End-User`.
   - Resolves remote media by sending a `Request Video` command to external `YouTube Servers` and receiving the `Raw Audio`.
   - Extracts and sanitizes the contents, passing a unified `Sanitized Raw Text` stream down the pipeline.

2. **Process 2.0 (Vectorize Data)**
   - Receives the sanitized text and applies mathematical token splitting.
   - Generates the dense sentence embeddings and maps them with descriptive JSON.
   - Pushes the resulting `Float Embeddings + Metadata` safely into `Data Store D2` (Qdrant Vector Store).

3. **Process 3.0 (Process Query)**
   - Triggered when the `End-User` submits conversational `Query Text`.
   - Interacts with `Data Store D1` (PostgreSQL Session DB) to safely `Validate JWT` auth credentials.
   - Converts the natural query into a `Vectorized Query` and executes a similarity search against `D2` (Qdrant).
   - Retrieves the `Top-K Retrieved Context Chunks` and forwards them alongside the original query as a `Contextual Payload`.

4. **Process 4.0 (Synthesize Answer)**
   - Accepts the compiled contextual payload.
   - Executes the core generative Large Language Model (LLM) processing.
   - Outputs the final `Generated Markdown` text directly to the `End-User`.
   - Capable of simultaneously utilizing Text-to-Speech logic to return a spoken `Audio Summary` to the `End-User`.
