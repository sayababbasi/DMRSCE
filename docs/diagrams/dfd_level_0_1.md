# Data Flow Diagrams (DFD)

## DFD Level 0 (Context Diagram)

```mermaid
graph TD
    User((User))
    Admin((Admin))
    
    System[DMRSCE System]
    
    YT[YouTube API]
    LLM[Local LLM / LLaMA]
    STT[Whisper API / Engine]
    
    User -- Uploads PDF / YT URL --> System
    User -- Ask Question --> System
    User -- Request Audio Summary --> System
    
    System -- Returns Summary / Audio --> User
    System -- Returns Answer --> User
    
    System -- Fetch Video Info / Audio --> YT
    System -- Transcribe Audio --> STT
    System -- Generate Text/Answer --> LLM
    
    Admin -- View Metrics --> System
```

## DFD Level 1 (Main Processes)

```mermaid
graph TD
    User((User))
    
    P1((1.0\nIngest Media))
    P2((2.0\nExtract & Chunk))
    P3((3.0\nVector Embedding))
    P4((4.0\nQ&A and Summarization))
    
    D1[(PostgreSQL DB)]
    D2[(Qdrant Vector DB)]
    D3[(File Storage)]
    
    User -- PDF / YT URL --> P1
    P1 -- Raw File/Audio --> D3
    P1 -- Meta Data --> D1
    
    D3 -- Read File --> P2
    P2 -- Chunks --> P3
    P2 -- Transcript/Extracted Text --> D1
    
    P3 -- Generate Embeddings --> P3
    P3 -- Store Vectors --> D2
    
    User -- Prompt/Query --> P4
    P4 -- Fetch Context --> D2
    D2 -- Return Top-K Chunks --> P4
    
    P4 -- Format Answer --> User
    P4 -- Log QA History --> D1
```
