# Figure 5.11: Sequence Diagram Mapping Cross-Component Execution Lifelines

The Sequence Diagram explicitly maps the dynamic, synchronous and asynchronous messages passed across the network and system boundaries. It illustrates the complete lifecycle of an HTTP request from initiation to completion, tracking how data flows across the isolated architectural components during a live Retrieval-Augmented Generation query.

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

## Description of Cross-Component Lifelines

Based formally on the documentation outlined in the system's Software Design Specification, the execution lifelines track data precisely as follows:

1. **User Initiation**: The End-User interacts with the active `Next.js Frontend` UI, submitting a semantic text query.
2. **API Delegation**: The `Next.js Frontend` packages the query and `session_id`, transmitting an asynchronous POST request to the `FastAPI Backend`.
3. **Internal Compute**: The `FastAPI Backend` processes the raw text locally using `SentenceTransformers` to generate a 384-dimensional query embedding.
4. **Vector Searching**: The backend initiates a synchronous gRPC/REST call across the network boundary to the `Qdrant VectorDB`, executing a mathematical distance search for the Top-5 matching chunks.
5. **Conditional Routing**: The `Qdrant VectorDB` returns the chunks. A conditional `alt` frame evaluates the similarity scores:
   - If the score strictly exceeds the safety threshold, the backend generates a bounded prompt and routes it to the `LLaMA 3.1 Service` for generative inference.
   - If the score fails the threshold, it bypasses the LLM to construct a safe fallback rejection response, preventing hallucinations.
6. **Delivery and Termination**: The final JSON response is securely pushed back to the `Next.js Frontend` UI, which renders the markdown for the user and safely deactivates the API lifeline.

## Sequence Diagram Syntax Description

| UML Element | Description within Cross-Component Context |
| :--- | :--- |
| **Participant Lifeline** | The vertical dashed line representing the continuous lifespan of a specific system component (e.g., the FastAPI Backend) during the interaction sequence. |
| **Activation Box** | The thin vertical rectangle denoting the specific period during which a component is actively computing data or waiting for a blocked response. |
| **Synchronous Message** | Solid line (`->>`) indicating a blocking call where the sender waits for the receiver to process the execution (e.g., the UI waiting for the API response). |
| **Return Message** | Dashed line (`-->>`) indicating the return of the data payload back to the originating caller. |
| **Alternative Frame (alt)** | The bounding box used to represent conditional "if-else" branching logic during the execution timeline. |
