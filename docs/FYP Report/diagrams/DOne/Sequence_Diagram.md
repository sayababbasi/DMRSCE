# Figure 5.7: Sequence Diagram for Retrieval-Augmented Question Answering in D-MRSCE

The Sequence Diagram models the dynamic, time-based interactions between the primary architectural components during a live Retrieval-Augmented Generation (RAG) query execution. It explicitly maps the synchronous and asynchronous messages passed across the network and system boundaries, illustrating the lifecycle of an HTTP request from initiation to completion.

## Sequence Diagram Model

```mermaid
sequenceDiagram
    autonumber
    
    actor User as End-User
    participant UI as Next.js Frontend
    participant API as FastAPI Backend
    participant VDB as Qdrant VectorDB
    participant LLM as LLaMA 3.1 Service

    User->>UI: Submits text query (e.g., "Summarize findings")
    activate UI
    
    UI->>API: POST /api/chat {query, session_id}
    activate API
    
    API->>API: Generate Query Embedding (SentenceTransformers)
    
    API->>VDB: gRPC/REST: Search(Query Vector, Top-K=5)
    activate VDB
    VDB-->>API: Return [List of Document Chunks + Scores]
    deactivate VDB
    
    alt Cosine Similarity > Threshold
        API->>API: Construct Context-Bounded Prompt Template
        API->>LLM: Execute Generation (Prompt)
        activate LLM
        LLM-->>API: Stream output tokens (Synthesized Answer)
        deactivate LLM
    else No Matching Context Found
        API->>API: Construct Fallback Rejection Prompt
    end
    
    API-->>UI: Return JSON Response {answer_text, sources}
    deactivate API
    
    UI-->>User: Render formatted Markdown response
    deactivate UI
```

## Detailed Execution Lifelines Description

Based directly on the D-MRSCE System Design Specification, the time-based interactions are modeled as follows:

1. **Query Initiation**: The `End-User` initiates the process by submitting a semantic text query to the `Next.js Frontend` UI.
2. **API Interaction**: The `Next.js Frontend` packages the query string along with the active session state (`session_id`) and sends an asynchronous POST request to the `FastAPI Backend`.
3. **Internal Vectorization**: The `FastAPI Backend` processes the raw text internally, leveraging local `SentenceTransformers` to generate a high-dimensional mathematical query embedding.
4. **Vector Retrieval**: The `FastAPI Backend` synchronously connects to the `Qdrant VectorDB` via gRPC/REST, searching for the top 5 document chunks closest in the multi-dimensional vector space to the query vector.
5. **Score Evaluation (Conditional)**: The `Qdrant VectorDB` returns the chunks and their exact cosine similarity scores. A conditional (`alt`) block dynamically branches execution:
   - **Similarity > Threshold**: The backend constructs a structured context-bounded prompt template and executes a generative request against the `LLaMA 3.1 Service`. The LLM streams the output tokens securely back to the API.
   - **No Matching Context**: If the mathematical threshold is not met, the generative API call is bypassed, and the backend formulates a safe fallback rejection response to actively prevent neural hallucination.
6. **Delivery**: The final JSON payload, containing the synthesized answer and source citations, is returned across the network to the `Next.js Frontend`.
7. **Final Rendering**: The frontend renders the structured Markdown directly to the user's interface, terminating the interaction lifecycle.

## UML Element Syntax Description

| UML Element | Visual Representation | Description within D-MRSCE Context |
| :--- | :--- | :--- |
| **Participant Lifeline** | Vertical dashed line under boxes | Represents the lifespan of a specific system component (e.g., the FastAPI Backend) during the interaction sequence. |
| **Activation Box** | Thin vertical rectangle | Denotes the period during which a component is actively processing data or awaiting a response block. |
| **Synchronous Message** | Solid line with solid arrowhead `->>` | Indicates a blocking call where the sender waits for the receiver to process the message (e.g., the UI waiting for the API). |
| **Return Message** | Dashed line with open arrowhead `-->>` | Indicates the return of data back to the caller (e.g., Qdrant returning Top-K vectors). |
| **Alternative Frame (alt)** | Bounding box with condition | Represents conditional "if-else" branching logic during the execution timeline (e.g., handling low similarity scores). |
