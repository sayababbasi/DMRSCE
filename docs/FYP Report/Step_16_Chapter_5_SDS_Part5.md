### 5.4.5 Data Flow Diagrams (DFDs)
The Data Flow Diagrams mathematically model how information moves through the D-MRSCE architecture. Adhering to the Gane and Sarson formatting conventions, these models illustrate the flow of data payloads between external entities, logical cognitive processes, and persistent data stores. The system is modeled across three levels of decomposition to provide both macroscopic and microscopic views of the data pipeline.

#### 5.4.5.1 Figure 5: Context Diagram (Level 0 DFD)
The Level 0 Context Diagram establishes the absolute system boundary. It treats the entire D-MRSCE application as a single, encapsulated process (Process 0) and maps all incoming and outgoing data flows relative to the external entities interacting with it.

```mermaid
flowchart LR
    %% Gane and Sarson Entity Styling
    classDef entity fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,shape:rect;
    classDef process fill:#fff3e0,stroke:#d35400,stroke-width:2px,shape:circle;

    %% Nodes
    E1[End-User]:::entity
    E2[YouTube Public Servers]:::entity
    P0((0.0<br>D-MRSCE<br>System)):::process

    %% Flows
    E1 -->|Upload PDF File / Paste URL| P0
    E1 -->|Submit Natural Language Query| P0
    
    P0 -->|Return Formatted Markdown Answer| E1
    P0 -->|Stream Synthesized .WAV Summary| E1
    
    P0 -->|Request Media Stream| E2
    E2 -->|Return Raw Audio Data| P0
```
<br>
<div align="center"><b>Figure 5: Context Diagram (Level 0 DFD) mapping Absolute System Boundaries</b></div>
<br>

#### 5.4.5.2 Figure 6: Diagram 0 (Level 1 DFD)
Diagram 0 explodes the single process from the Context Diagram into the system's primary sub-processes. It reveals the internal flow of multimodal data as it is transformed from raw ingestion into high-dimensional vectors, and finally into generative outputs. It also introduces the primary Data Stores.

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
<br>
<div align="center"><b>Figure 6: Diagram 0 (Level 1 DFD) exploding Internal Core Processes and Data Stores</b></div>
<br>

#### 5.4.5.3 Figures 7 & 8: Lower-Level Diagrams (Level 2 DFDs)
The Level 2 DFDs further decompose the complex sub-processes from Diagram 0 to reveal the functional primitives occurring inside the FastAPI backend.

**Figure 7** explodes Process 1.0 (Ingest Media), detailing how distinct modalities are parsed differently before converging into a unified text stream.

```mermaid
flowchart LR
    classDef process fill:#fff3e0,stroke:#d35400,stroke-width:2px,shape:circle;
    
    In1[Raw PDF File] --> P1_1
    In2[YouTube URL] --> P1_2
    
    P1_1((1.1<br>Parse PDF<br>via PyMuPDF)):::process
    P1_2((1.2<br>Download Media<br>via yt-dlp)):::process
    P1_3((1.3<br>Transcribe Audio<br>via Whisper)):::process
    P1_4((1.4<br>Sanitize Text<br>Stream)):::process

    P1_2 -->|Raw Audio| P1_3
    P1_1 -->|Unformatted Text| P1_4
    P1_3 -->|Timestamped Transcript| P1_4
    
    P1_4 --> Out1[Unified Text Output to Process 2.0]
```
<br>
<div align="center"><b>Figure 7: Level 2 DFD (Explosion of Process 1.0 - Ingest Media)</b></div>
<br>

**Figure 8** explodes Process 4.0 (Synthesize Answer), detailing the interaction between the contextual payloads retrieved from Qdrant, the LLaMA 3.1 LLM, and the MeloTTS engine.

```mermaid
flowchart TD
    classDef process fill:#fff3e0,stroke:#d35400,stroke-width:2px,shape:circle;
    
    In1[Query + Context Chunks] --> P4_1
    
    P4_1((4.1<br>Construct<br>RAG Prompt)):::process
    P4_2((4.2<br>Execute LLM<br>Inference)):::process
    P4_3((4.3<br>Synthesize TTS<br>Audio)):::process

    P4_1 -->|Strict Prompt Template| P4_2
    P4_2 -->|Streamed Text Tokens| Out1[Format Markdown for UI]
    
    P4_2 -->|Completed Text Payload| P4_3
    P4_3 -->|Encoded .WAV| Out2[Stream Audio to UI]
```
<br>
<div align="center"><b>Figure 8: Level 2 DFD (Explosion of Process 4.0 - Synthesize Answer)</b></div>
<br>

By structuring the data flow in this hierarchical manner, the software design ensures that data mutation only occurs within authorized processing nodes, mathematically protecting the integrity of the semantic vectors stored in Qdrant.

<div style="page-break-after: always;"></div>
