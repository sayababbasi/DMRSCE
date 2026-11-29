# Figure 6.2: AI Runtime Architecture of D-MRSCE

The AI Runtime Architecture structurally isolates the localized machine learning operations executed within the backend. It models how the three primary cognitive engines—Speech-to-Text, Embeddings, and Generation—are loaded into the system's RAM and VRAM using specialized Python bindings, guaranteeing zero reliance on external cloud inference APIs.

## AI Runtime Architecture Model

```mermaid
flowchart TD
    %% Styling
    classDef host fill:#eceff1,stroke:#607d8b,stroke-width:2px;
    classDef llm fill:#fce4ec,stroke:#d81b60,stroke-width:2px;
    classDef asr fill:#e0f7fa,stroke:#00838f,stroke-width:2px;
    classDef embed fill:#f1f8e9,stroke:#558b2f,stroke-width:2px;
    classDef memory fill:#fff3e0,stroke:#d35400,stroke-width:2px,shape:cylinder;

    subgraph Hardware Environment [Host Hardware (RAM / VRAM)]
        MEM[(Hardware Memory Allocation)]:::memory
        
        subgraph Python Runtime [Local Python 3.10+ Execution Space]
            %% Wrappers and Bindings
            WRAP1[HuggingFace 'transformers' Library]:::host
            WRAP2[Native Python Instantiation]:::host
            WRAP3[llama-cpp-python C++ Bindings]:::host
            
            %% AI Models
            EMB[Embedding Engine:<br>Sentence-Transformers all-MiniLM]:::embed
            STT[Speech-to-Text Engine:<br>OpenAI Whisper]:::asr
            GEN[Generative Engine:<br>LLaMA 3.1 8B Instruct]:::llm
            
            %% Relationships
            WRAP1 --> EMB
            WRAP2 --> STT
            WRAP3 --> GEN
            
            %% Memory allocation
            EMB -.- MEM
            STT -.- MEM
            GEN -.- MEM
        end
    end
    
    %% Inputs
    InText[Chunked PDF Strings] --> EMB
    InAudio[yt-dlp .m4a Audio Stream] --> STT
    InPrompt[RAG Prompt Array] --> GEN
    
    %% Outputs
    STT -->|Transcribed Text| EMB
    EMB -->|384-Dimensional Vectors| OutQdrant[Qdrant Vector Engine]
    GEN -->|Synthesized Markdown| OutUI[FastAPI Response]
```

## Detailed Model Implementation Breakdown

Based directly on the `Chapter 6` deployment documentation, the AI Runtime explicitly protects data privacy by executing models securely on local hardware:

1. **Generative Engine (LLaMA 3.1)**
   - **Model:** LLaMA 3.1 (8B parameters) optimized for instruction following.
   - **Runtime Optimization:** To dramatically reduce the VRAM overhead required by an 8 billion parameter model, it is deployed as a highly quantized `.gguf` file.
   - **Binding:** Executed using `llama-cpp-python`. This wrapper bridges Python to highly optimized C++ inference logic, safely streaming output tokens without exhausting local hardware limits.

2. **Speech-to-Text Engine (OpenAI Whisper)**
   - **Model:** Local installation of OpenAI's Whisper model.
   - **Runtime Optimization:** Instantiated directly via native Python logic without API keys.
   - **Binding:** Captures the raw `.m4a` streams downloaded concurrently by the `yt-dlp` tool and processes them directly in local memory to yield mathematically accurate timestamps and transcripts.

3. **Embedding Engine (Sentence-Transformers)**
   - **Model:** The `all-MiniLM` variant, selected for its extreme computational speed and robust dense representations.
   - **Runtime Optimization:** Relies on the HuggingFace `transformers` ecosystem to execute.
   - **Binding:** Converts raw text strings (both originating from PyMuPDF and the Whisper transcriptions) into absolute 384-dimensional float arrays prior to persistence indexing.
