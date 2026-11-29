# Figure 5.3: Interaction Between Architectural Layers of the Deep Multimodal Retrieval Summarization Chat Engine (D-MRSCE)

To understand how the multi-tiered architecture operates dynamically during a live query execution, the Sequence Diagram models the precise, time-based interactions between the primary architectural components. It explicitly maps the synchronous and asynchronous messages passed across the network and system boundaries, illustrating the complete lifecycle of a Retrieval-Augmented Generation (RAG) HTTP request from initiation to completion.

## Sequence Diagram Model (Cross-Component Interactions)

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

## Detailed Interaction Lifecycle Instructions

Based on the execution lifelines of the D-MRSCE system, the architectural layers interact in the following sequence:

1. **Query Initiation**: The `End-User` interacts with the Interaction Layer (`Next.js Frontend`) by submitting a text query.
2. **API Request Initiation**: The `Next.js Frontend` packages the query and the active session ID, then sends an asynchronous `POST /api/chat` request across the network boundary to the Processing Layer (`FastAPI Backend`).
3. **Internal Vectorization**: The `FastAPI Backend` internally processes the raw text query, passing it to Sentence-Transformers to generate a high-dimensional query embedding.
4. **Vector Database Interaction**: The `FastAPI Backend` executes a synchronous gRPC/REST search query against the Data Layer (`Qdrant VectorDB`), requesting the top 5 closest matching document vectors.
5. **Context Retrieval Return**: The `Qdrant VectorDB` returns the requested list of document chunks alongside their cosine similarity scores back to the `FastAPI Backend`.
6. **Conditional Generative Branching (Alt Frame)**:
   - **Condition 1 (Cosine Similarity > Threshold)**: The backend constructs a strict, context-bounded prompt template. It then passes this prompt via an asynchronous network call to the Inference Layer (`LLaMA 3.1 Service`). The LLM generates the answer and streams the output tokens back to the API.
   - **Condition 2 (No Matching Context Found)**: If the vector similarity scores are too low, the API bypasses the Inference Layer entirely and internally constructs a fallback rejection response to prevent hallucination.
7. **HTTP Response Delivery**: The `FastAPI Backend` wraps the final synthesized answer (or fallback text) alongside citation sources into a JSON payload and returns it to the `Next.js Frontend`.
8. **Final Rendering**: The `Next.js Frontend` renders the formatted Markdown response, successfully completing the user's interaction cycle.

## Sequence Diagram Syntax Description

| UML Element | Visual Representation | Description within D-MRSCE Context |
| :--- | :--- | :--- |
| **Participant Lifeline** | Vertical dashed line under boxes | Represents the lifespan of a specific system component (e.g., the `FastAPI Backend`) during the interaction sequence. |
| **Activation Box** | Thin vertical rectangle | Denotes the specific period during which a component is actively processing data, computing vectors, or awaiting a blocked response. |
| **Synchronous Message** | Solid line with solid arrowhead `->>` | Indicates a blocking call where the sender waits for the receiver to process the message (e.g., the `UI` waiting for the `API`). |
| **Return Message** | Dashed line with open arrowhead `-->>` | Indicates the return of data payload back to the caller (e.g., Qdrant returning the Top-K vectors to the API). |
| **Alternative Frame (`alt`)** | Bounding box with condition | Represents conditional "if-else" branching logic during the execution timeline (e.g., conditionally interacting with the LLM only if cosine similarity is high enough). |
