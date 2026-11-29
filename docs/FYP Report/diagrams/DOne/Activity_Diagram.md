# Figure 4.2: Activity Diagram of the Deep Multimodal Retrieval Summarization Chat Engine (D-MRSCE)

The Activity Diagram models the exact step-by-step operational flow executed by the system when an end-user submits a multimodal query against the localized knowledge base. It highlights the asynchronous parallel processing and mathematical vectorization required to achieve Retrieval-Augmented Generation (RAG).

## Activity Diagram Model

```mermaid
stateDiagram-v2
    [*] --> User_Submits_Query: Enter Chat Prompt
    User_Submits_Query --> Validate_Session
    
    state Validate_Session {
        [*] --> Check_JWT
        Check_JWT --> Valid: Yes
        Check_JWT --> [*]: Invalid Token (Reject)
    }

    Validate_Session --> Extract_Session_Context: Valid JWT
    Extract_Session_Context --> Vectorize_Query: Route to Sentence-Transformers
    
    state Vectorize_Query {
        [*] --> Generate_Dense_Vector
        Generate_Dense_Vector --> 384_Dim_Float_Array
    }
    
    Vectorize_Query --> Query_Vector_Database
    
    state Query_Vector_Database {
        [*] --> Execute_Cosine_Similarity
        Execute_Cosine_Similarity --> Retrieve_Top_K_Chunks
    }
    
    Query_Vector_Database --> Context_Found_Check
    
    state Context_Found_Check <<choice>>
    Context_Found_Check --> Context_Summarizer_Engine : Similarity Score > Threshold
    Context_Found_Check --> Generate_Fallback_Response : Similarity Score < Threshold
    
    Generate_Fallback_Response --> Return_Response: "No relevant data found."
    
    state Context_Summarizer_Engine {
        [*] --> Build_RAG_Prompt
        Build_RAG_Prompt --> Execute_LLaMA_Inference
        Execute_LLaMA_Inference --> Synthesize_Answer
    }
    
    Context_Summarizer_Engine --> Return_Response
    Return_Response --> TTS_Trigger_Check
    
    state TTS_Trigger_Check <<choice>>
    TTS_Trigger_Check --> Audio_Synthesizer : User requests Audio
    TTS_Trigger_Check --> [*] : Text-only display
    
    state Audio_Synthesizer {
        [*] --> Process_MeloTTS
        Process_MeloTTS --> Stream_WAV_File
    }
    
    Audio_Synthesizer --> [*]: Play Audio in UI
```

## Detailed Workflow Instructions

Based precisely on the architecture of D-MRSCE as defined in the System Design Specification, the operational flow follows these specific steps:

1. **User Submits Query**: The operational flow initiates when a user enters a chat prompt into the system.
2. **Validate Session**: The system verifies the user's authentication state via JSON Web Tokens (JWT).
   - If the token is **Invalid**, the request is immediately rejected (`Invalid Token (Reject)`).
   - If the token is **Valid**, the workflow proceeds.
3. **Extract Session Context**: The system retrieves ongoing session history data required for conversational context.
4. **Vectorize Query**: The text query is routed to the `Sentence-Transformers` AI embedding module.
   - **Generate Dense Vector**: The text is mathematically transformed into a `384_Dim_Float_Array` (a 384-dimensional dense vector representation).
5. **Query Vector Database**: The generated query vector is sent to the vector database.
   - **Execute Cosine Similarity**: The system executes a mathematical distance check against pre-indexed vectors in the database.
   - **Retrieve Top-K Chunks**: The closest matching document chunks are returned for contextual grounding.
6. **Context Found Check**: A conditional decision node evaluates the similarity score against a defined confidence threshold.
   - **Similarity Score < Threshold**: Branches to `Generate_Fallback_Response`, where the system formulates a "No relevant data found" response to prevent LLM hallucinations.
   - **Similarity Score > Threshold**: Branches to the `Context_Summarizer_Engine` to proceed with augmented generation.
7. **Context Summarizer Engine**: 
   - **Build RAG Prompt**: The system injects the retrieved knowledge chunks and the user's original query into a standardized prompt template.
   - **Execute LLaMA Inference**: The RAG prompt is processed by the localized LLM.
   - **Synthesize Answer**: An accurate, contextually grounded textual answer is formulated.
8. **Return Response**: The synthesized text (or fallback message) is staged.
9. **TTS Trigger Check**: A conditional decision node evaluates if the user requires multimodal audio output.
   - **Text-only display**: The system directly terminates this branch and displays the text.
   - **User requests Audio**: Branches to the `Audio_Synthesizer`.
10. **Audio Synthesizer**:
    - **Process MeloTTS**: The text response is routed to the MeloTTS processing engine to generate speech.
    - **Stream WAV File**: The system streams the resulting `.wav` file back to the frontend.
    - **Play Audio in UI**: The synthesized audio is played, marking the successful termination of the query workflow.

## Activity Diagram Syntax Description

| UML Element | Description within D-MRSCE Context |
| :--- | :--- |
| **Initial Node (`[*]`)** | Marks the absolute beginning of the query execution workflow. |
| **Activity / State** | Represents a specific functional computation executed by the backend API (e.g., `Vectorize_Query`). |
| **Decision Node (`<<choice>>`)** | Denotes conditional branching logic based on mathematical constraints (e.g., checking if the cosine similarity score meets the confidence threshold). |
| **Control Flow (`-->`)** | Indicates the sequential direction of execution passing from one cognitive state to the next. |
| **Activity Final Node (`[*]`)** | Marks the successful termination of the workflow and the return of HTTP response data to the frontend. |
