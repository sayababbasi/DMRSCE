## 4.3 Specific Requirements

### 4.3.1 External Interfaces

The D-MRSCE application is deeply integrated across multiple operational domains. The following subsections define the specific logic governing how the software interacts with users, external hardware, distinct software ecosystems, and communication protocols.

#### 4.3.1.1 User Interfaces
The system relies on a responsive, client-side Single Page Application (SPA) designed to minimize cognitive friction. 
*   **Framework:** Built entirely with Next.js 15 (React 19) and styled using Tailwind CSS for rapid, uniform component styling.
*   **Dashboard Logic:** Upon authentication, users are presented with a primary workspace where they can manage uploaded files (PDFs) and imported YouTube links. 
*   **Chat Console:** A dedicated, persistent interface allowing users to issue natural language queries against their selected documents. The UI must support Markdown rendering for LLM responses, displaying code blocks, bold emphasis, and structured lists accurately.
*   **Media Playback Controls:** Integrated UI components to play generated Text-to-Speech (MeloTTS) audio summaries and directly link to YouTube timestamps corresponding to retrieved video transcripts.

#### 4.3.1.2 Hardware Interfaces
As a heavily localized AI engine, the software enforces strict hardware interface requirements:
*   **GPU Acceleration:** The backend API must interface directly with NVIDIA CUDA toolkits to leverage physical GPU VRAM. Running an 8-Billion parameter LLM (LLaMA 3.1) and Whisper requires a minimum of 8GB-12GB of dedicated VRAM for optimal, low-latency inferencing.
*   **CPU Fallback:** In the absence of a compatible GPU, the `llama.cpp` runtime must gracefully fallback to CPU-only execution, interfacing with the host system's RAM (minimum 16GB required). 

#### 4.3.1.3 Software Interfaces
The application architecture comprises several distinct, interconnected software subsystems:
*   **PostgreSQL (Relational Database):** Interfaced via Python's SQLAlchemy Object-Relational Mapper (ORM). It strictly manages normalized tabular data, including `users`, `sessions`, and `document_metadata`.
*   **Qdrant (Vector Database):** Interfaced via its official Python client. It handles the storage and high-speed retrieval of multi-dimensional float arrays (embeddings) and their associated JSON payloads (e.g., page numbers, timestamps).
*   **AI Model Runtimes:**
    *   *LLaMA 3.1:* Interfaced via the `llama-cpp-python` bindings, allowing FastAPI to issue generative commands to the quantized `.gguf` weights.
    *   *Sentence-Transformers:* Loaded natively into the Python environment via the HuggingFace `transformers` library to execute text-to-vector transformations.
    *   *yt-dlp:* Executed via Python's `subprocess` module as an external command-line interface to extract media streams.

#### 4.3.1.4 Communication Interfaces
*   **Protocol:** All communication between the Next.js frontend and the FastAPI backend occurs over standard HTTP/1.1 (or HTTP/2) RESTful API protocols.
*   **Data Serialization:** Payloads are strictly formatted in JSON (JavaScript Object Notation). 
*   **Asynchronous Processing:** Long-running processes (e.g., extracting an hour-long video) are managed asynchronously. The API utilizes FastAPI's `BackgroundTasks` to free the HTTP connection, preventing client-side timeout errors.

### 4.3.2 Functional Requirements

The following defines the absolute functional capabilities the software must perform to satisfy the operational parameters of the project.

*   **FR-1: PDF Data Ingestion**
    *   The system SHALL provide an endpoint to accept binary file uploads in `.pdf` format.
    *   The system SHALL invoke the PyMuPDF library to programmatically parse and extract the text layer from every page of the document while attempting to preserve original paragraph sequencing.
*   **FR-2: YouTube Media Extraction**
    *   The system SHALL accept a standard YouTube URL from the user via the UI.
    *   The system SHALL validate the URL and trigger an asynchronous `yt-dlp` subprocess to download the optimal audio stream (e.g., `m4a` or `mp3` format) to a localized temporary directory.
*   **FR-3: Automatic Speech Recognition (Transcription)**
    *   Upon successful audio extraction, the system SHALL route the audio file to the localized OpenAI Whisper model.
    *   The system SHALL generate a complete textual transcript, ensuring that temporal metadata (start and end timestamps) are appended to corresponding sentence blocks.
*   **FR-4: Semantic Chunking and Vectorization**
    *   The system SHALL implement an intelligent text-splitting algorithm to divide raw PDF text and YouTube transcripts into overlapping semantic chunks (e.g., 500 tokens with a 50-token overlap).
    *   The system SHALL pass these chunks through a pre-loaded `Sentence-Transformer` model to generate high-dimensional vector embeddings for each chunk.
*   **FR-5: Vector Indexing and Storage**
    *   The system SHALL securely connect to the Qdrant database and construct a dedicated collection index for the uploaded media.
    *   The system SHALL insert the generated vector embeddings alongside their original text strings and contextual metadata (e.g., source file ID, page number, timestamp) into Qdrant.
*   **FR-6: Retrieval-Augmented Query Execution (Chat)**
    *   The system SHALL accept natural language queries from the user targeting a specific document or video.
    *   The system SHALL vectorize the incoming query and execute a cosine-similarity search against Qdrant, retrieving the Top-K most mathematically relevant knowledge chunks.
*   **FR-7: Context-Grounded Generative Response**
    *   The system SHALL dynamically construct a strict prompt template containing the user's query and the retrieved contextual chunks.
    *   The system SHALL pass this constructed prompt to the LLaMA 3.1 LLM, instructing it to synthesize a conversational answer strictly bounded by the provided context to mathematically eliminate hallucinated responses.
*   **FR-8: Text-to-Speech Synthesis (Audio Summarization)**
    *   Upon generation of an LLM response or summary, the system SHALL allow the user to request an audio translation.
    *   The system SHALL route the generated text through the localized MeloTTS engine, synthesizing a highly natural `.wav` or `.mp3` audio file, and returning the audio stream to the frontend for playback.
*   **FR-9: Secure Authentication & Authorization**
    *   The system SHALL require users to register and authenticate using secure password hashing (e.g., Bcrypt).
    *   The system SHALL issue JSON Web Tokens (JWT) to securely manage API session states, ensuring users can only access and query documents they have personally uploaded.

<div style="page-break-after: always;"></div>
