# System Context Diagram of the Deep Multimodal Retrieval Summarization Chat Engine (D-MRSCE)

The System Context Diagram (Level 0 Data Flow Diagram) establishes the absolute boundary of the software architecture. Utilizing Gane and Sarson formatting conventions, it treats the entire D-MRSCE application as a single, encapsulated master process. This model maps all incoming and outgoing data payloads relative to the external entities interacting directly with the system.

## System Context Diagram Model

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

## Detailed Data Flow Instructions

Based precisely on the Level 0 DFD logic defining the absolute boundaries of the system, the interactions are isolated into the following key payloads:

1. **Central Process (`0.0: D-MRSCE System`)**
   - The entire engine is abstracted into a single, unified computation node (`Process 0`). All internal mechanics—such as vectorization, database storage, PyMuPDF parsing, and LLaMA 3.1 inference logic—are purposefully hidden at this structural level to clearly isolate external network and user dependencies.

2. **External Entity: `End-User`**
   - **Incoming Data to System**: 
     - The user interacts with the system by transmitting multimodal data payloads: either uploading a `PDF File` or pasting a `YouTube URL`.
     - The user also transmits `Natural Language Queries` aimed at retrieving data from the ingested documents or videos.
   - **Outgoing Data from System**:
     - The system completes its generative inference and returns a `Formatted Markdown Answer` directly to the user's interface.
     - If multimodal audio is requested, the system streams a `Synthesized .WAV Summary` back to the user.

3. **External Entity: `YouTube Public Servers`**
   - **Incoming Data to System**:
     - When the system receives a YouTube URL from the user, the core D-MRSCE engine initiates an external HTTP `Request Media Stream` to the external YouTube servers.
   - **Outgoing Data from System**:
     - The YouTube servers authenticate the request and return the `Raw Audio Data` stream back into the D-MRSCE ingestion pipeline, allowing it to be subsequently processed by the internal ASR (Whisper) engine.
