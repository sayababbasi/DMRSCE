# Figure 6.4: Retrieval-Augmented Generation Workflow

The Retrieval-Augmented Generation (RAG) Workflow models the deterministic logic actively enforcing hallucination prevention within the system. It visualizes how the backend strictly bounds the generative capabilities of the local LLaMA 3.1 engine by injecting mathematically relevant chunks into a rigidly formatted prompt template prior to neural inference.

## RAG Workflow Model

```mermaid
flowchart TD
    %% Styling
    classDef llm fill:#fce4ec,stroke:#d81b60,stroke-width:2px,shape:rect;
    classDef process fill:#fff3e0,stroke:#d35400,stroke-width:2px,shape:rect;
    classDef prompt fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,shape:note;
    classDef data fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,shape:cylinder;

    %% Nodes
    UserQuery[End-User Submits Analytical Query] --> API[FastAPI Backend Orchestrator]:::process
    API -->|Vectorized Cosine Similarity Search| Qdrant[(Qdrant Vector Engine)]:::data
    
    %% RAG Formulation
    Qdrant -->|Return Top-K Semantic Chunks| PromptEngine
    API -->|Raw Query Text| PromptEngine
    
    subgraph Deterministic RAG Module [Prompt Engineering Aggregator]
        PromptEngine[Python API Template Constructor]:::process
        
        Template[<b>Strict System Prompt:</b><br/>[INST] You are D-MRSCE...<br/>Strictly use ONLY the retrieved context...<br/>If the answer is not contained, explicitly state:<br/>'I cannot answer this...'<br/>&lt;Context&gt; {retrieved_chunks} &lt;/Context&gt;<br/>Question: {user_query} [/INST]]:::prompt
        
        PromptEngine -->|Inject Variables into F-String| Template
    end
    
    %% Neural Inference
    Template -->|Pass Payload via llama-cpp-python| LLaMA[LLaMA 3.1 8B Instruct Model]:::llm
    
    LLaMA --> Validation{Is Data inside Context?}
    
    Validation -->|Yes - Statistically Probable| ValidOut[Generate Strictly Grounded Markdown]
    Validation -->|No - Context Missing| RejectOut[Output Safety Fallback String]
    
    ValidOut --> Final[Stream Response to Next.js UI]
    RejectOut --> Final
```

## Detailed Generation Implementation Instructions

Based exactly on the code defined in Section 6.2.2 of the Implementation Chapter, the backend explicitly prevents data fabrication (hallucinations) through the following control flow:

1. **Information Retrieval**
   - The user's query is converted into a 384-dimensional vector and checked against the **Qdrant Vector Database**. 
   - Qdrant returns only the Top-K chunks of text that mathematically align with the user's intent. The LLM is completely isolated from this searching mechanism.

2. **The Deterministic RAG Prompt Module**
   - The FastAPI backend utilizes standard Python formatted strings (`f-strings`) to assemble the generative payload.
   - It constructs an explicitly rigid `[INST]` instruction block. The model is commanded to assume the role of "D-MRSCE, an expert academic assistant."
   - The exact text chunks retrieved from Qdrant are forcibly injected into the `<Context>` boundary, while the user's text is placed at the `Question:` variable marker.

3. **Hallucination Prevention Logic**
   - The `LLaMA 3.1` model does not search the internet; its entire observable universe is explicitly restricted to the string inside the `<Context>` tags.
   - The prompt contains a hardcoded fallback directive: *"If the answer is not contained within the context, explicitly state 'I cannot answer this based on the provided document.'"*
   - During neural inference, the weights statistically evaluate whether the question can be resolved by the provided data. If not, the engine aborts the generative attempt and simply outputs the safe fallback string, actively avoiding the creation of falsified (hallucinated) data for the end-user.
