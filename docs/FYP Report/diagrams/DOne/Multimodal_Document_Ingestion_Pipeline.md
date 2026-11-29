# Figure 6.3: Multimodal Document Ingestion Pipeline

The Multimodal Document Ingestion Pipeline establishes the programmatic foundation of the system. It illustrates the exact programmatic flow executed when extracting raw strings from external media. Specifically, it highlights the implementation of the overlapping sliding window chunking algorithm, which mathematically guarantees that critical context is not severed during vectorization.

## Ingestion Pipeline Model

```mermaid
flowchart TD
    %% Styling
    classDef process fill:#fff3e0,stroke:#d35400,stroke-width:2px,shape:rect;
    classDef extract fill:#e0f7fa,stroke:#00838f,stroke-width:2px,shape:circle;
    classDef data fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,shape:cylinder;

    %% Inputs
    In1[Raw PDF Upload] --> Extract1
    In2[YouTube Audio Stream] --> Extract2
    
    %% Extraction
    Extract1((PyMuPDF string extraction)):::extract
    Extract2((Whisper ASR extraction)):::extract
    
    Extract1 --> UnifiedText
    Extract2 --> UnifiedText
    
    UnifiedText[Unified Raw Text String] --> Tokenize
    
    %% Chunking Logic
    subgraph Sliding Window Chunking Algorithm [Contextual Chunking Implementation]
        Tokenize[Tokenize String Array]:::process
        Loop{Iterate via chunk_size: 500}:::process
        
        ExtractChunk[Extract Token Subset:<br>i to i + chunk_size]:::process
        OverlapStep[Advance Loop with Overlap:<br>i = i + (chunk_size - 50)]:::process
        
        Tokenize --> Loop
        Loop -->|Next Chunk| ExtractChunk
        ExtractChunk --> OverlapStep
        OverlapStep --> Loop
    end
    
    Loop -->|Iteration Complete| OutChunks
    
    %% Outputs
    OutChunks[(Array of Semantic Text Chunks)]:::data
    OutChunks --> Embed[Pass to Sentence-Transformers]
```

## Detailed Algorithmic Instructions

Based exactly on the code definitions provided in Section 6.2.1 of the Implementation Chapter, the ingestion pipeline relies heavily on programmatic string manipulation to prepare data for machine learning indexing:

1. **Text Extraction Nodes**
   - The pipeline natively accepts two distinct modalities. Uploaded documents trigger the **PyMuPDF (`fitz`)** parser which iterates over pages to pull raw textual blocks. YouTube audio streams bypass this parser entirely, mapping instead to the **OpenAI Whisper** instance to yield an identical text string structure. Both flows merge into a single `Unified Raw Text String`.

2. **Sliding Window Chunking Algorithm**
   - LLMs and vector embeddings are constrained by token limits. Therefore, the application executes a Python-based sliding window algorithm rather than splitting the string aggressively by arbitrary newline characters.
   - **Tokenization**: The raw string is broken into individual words or sub-word arrays.
   - **Iterative Extraction**: The script enters a mathematical `for` loop, extracting consecutive batches of exactly `500` tokens (`chunk_size`).
   - **The Overlap Variable**: Instead of stepping forward by 500 tokens for the next loop (which could cut a crucial sentence entirely in half), the algorithm steps forward by `450` tokens. This deliberate `overlap` of `50` tokens guarantees that the contextual meaning spanning across page breaks or paragraph endings is safely duplicated across adjacent chunks.

3. **Semantic Completion**
   - Once the iteration concludes, the memory array now holds a mathematically structured list of overlapping string chunks. This list is passed safely out of the ingestion pipeline and injected into the HuggingFace `Sentence-Transformers` wrapper for final dense vectorization.
