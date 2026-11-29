# Figure 4.4: Level 0 Data Flow Diagram of the Deep Multimodal Retrieval Summarization Chat Engine (D-MRSCE)

The Level 0 Data Flow Diagram (Context Diagram) establishes the absolute system boundary of the application as defined in the Software Requirements Specification. Adhering to Gane and Sarson formatting conventions, it treats the entire D-MRSCE software architecture as a single, encapsulated master process (Process 0), mapping all incoming and outgoing functional data payloads relative to the external entities interacting directly with it.

## Level 0 Data Flow Diagram Model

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

Based precisely on the project's Functional Requirements defining the absolute boundaries, interactions are isolated into the following key payloads:

1. **Central Process (`0.0: D-MRSCE System`)**
   - The entire multimodal retrieval and generative engine is abstracted into a single, unified computation node (`Process 0`). All internal mechanics (e.g., PyMuPDF parsing, Qdrant vectorization, and LLaMA 3.1 inference) are intentionally hidden at this macroscopic level to clearly define external network dependencies and user interfaces.

2. **External Entity: `End-User`**
   - **Incoming Data to System**: 
     - The user interacts with the system by transmitting multimodal data payloads: either uploading a raw `PDF File` or pasting a `YouTube URL`.
     - The user transmits `Natural Language Queries` aimed at retrieving analytical data from the ingested documents or transcribed videos.
   - **Outgoing Data from System**:
     - The system completes its generative inference and returns a `Formatted Markdown Answer` directly to the user's interface.
     - If multimodal audio is requested, the system streams a `Synthesized .WAV Summary` back to the user.

3. **External Entity: `YouTube Public Servers`**
   - **Incoming Data to System**:
     - When the system receives a YouTube URL from the user, the core D-MRSCE engine initiates an external HTTP `Request Media Stream` to the external YouTube servers.
   - **Outgoing Data from System**:
     - The YouTube servers authenticate the request and return the `Raw Audio Data` stream back into the D-MRSCE ingestion pipeline, fulfilling the Audio-Visual Processing requirement.
