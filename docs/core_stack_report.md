# D-MRSCE: Core Stack & Technology Report
**Deep Multimodal Retrieval & Summarization Chat Engine**

![Core Technology Diagram](file:///d:/MY%20FYP/Project%20Code/DMRSCE-main/docs/core_technology_diagram.png)

---

## 1. Executive Summary
The **D-MRSCE** project is built upon a modern, highly decoupled architecture. It utilizes a containerized microservices approach, dividing concerns between a React-based frontend client, a high-performance Python asynchronous backend, dedicated databases for both relational and high-dimensional vector data, and an entirely local Machine Learning (ML) inference suite.

By leveraging local ML models, the application guarantees 100% data privacy and offline capability, making it a robust solution for academic and enterprise document analysis.

---

## 2. Frontend Layer (Client-Side)
The frontend is built to deliver a premium, highly responsive user interface with real-time feedback.

- **Next.js (App Router):** The core React framework used for building the UI. Next.js was chosen for its file-system-based routing, server-side rendering capabilities, and optimized performance.
- **TypeScript:** Adds static typing to JavaScript, drastically reducing runtime errors and improving code maintainability across the complex application state.
- **Tailwind CSS:** A utility-first CSS framework used for rapid UI development, ensuring a responsive, modern, and consistent design system without writing custom CSS files.
- **Framer Motion:** Utilized for smooth micro-animations, gradient transitions, and responsive component interactions.
- **React Context API:** Manages the global state (e.g., user sessions, theme preferences) without relying on heavy third-party state managers like Redux.
- **Axios:** A promise-based HTTP client used to orchestrate asynchronous REST API calls to the backend, featuring built-in error handling and interceptors.

---

## 3. Backend Layer (Server-Side)
The backend acts as the orchestrator, handling heavy file processing, database transactions, and ML inference routing.

- **FastAPI (Python):** A modern, high-performance web framework for building APIs. Its asynchronous native design (`async/await`) ensures that heavy tasks like PDF processing and video downloading do not block concurrent user requests.
- **Pydantic:** Integrated tightly with FastAPI for strict data validation and serialization. It ensures that all incoming API requests and outgoing responses conform strictly to defined schemas.
- **SQLAlchemy:** The Python Object-Relational Mapper (ORM) used to bridge the gap between Python classes and PostgreSQL tables, making database transactions secure and developer-friendly.
- **PyMuPDF / pdfminer:** Python libraries used for the rapid and accurate extraction of text from uploaded PDF documents.
- **JWT (JSON Web Tokens):** Handles secure, stateless authentication.
- **Bcrypt:** Used for cryptographically hashing user passwords before they are stored in the database.

---

## 4. Database & Storage Layer
The system employs a dual-database strategy to handle vastly different types of data efficiently.

- **PostgreSQL (Relational Database):**
  - **Purpose:** Stores structured, relational data.
  - **Usage:** User accounts, credentials, uploaded document metadata, and historical chat logs. Ensures high data integrity and complex relational queries.
- **Qdrant (Vector Database):**
  - **Purpose:** Stores high-dimensional dense vector embeddings.
  - **Usage:** Powers the semantic similarity search engine. When a PDF is chunked and embedded, Qdrant indexes the vectors and performs ultra-fast Cosine Similarity searches to retrieve the most relevant facts during a chat query.
- **Redis (In-Memory Cache):**
  - **Purpose:** Session management and caching to reduce redundant processing and speed up repeated queries.
- **Local File System / Volumes:** Used to persist the large ML model weights (`/models`) and temporary data uploads (`/data/temp`) across server restarts.

---

## 5. Local Machine Learning Suite
The defining feature of D-MRSCE is its 100% local, privacy-first AI engine. No external APIs (like OpenAI or Anthropic) are used for inference.

- **Large Language Model (LLM):** 
  - **Model:** `Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf`
  - **Engine:** `llama-cpp-python`
  - **Purpose:** Provides the core intelligence, answering questions, summarizing text, and reasoning over the retrieved context. The `GGUF` format drastically reduces memory usage (quantization), allowing an 8-billion parameter model to run efficiently on standard consumer hardware.
- **Embedding Model:**
  - **Model:** `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`
  - **Purpose:** Converts document text chunks into 384-dimensional mathematical vectors, enabling the semantic search capabilities of the system.
- **Speech-to-Text (ASR):**
  - **Model:** `OpenAI Whisper (tiny.pt / base)`
  - **Purpose:** Automatically transcribes audio extracted from YouTube videos into highly accurate text, supporting multiple languages.
- **Text-to-Speech (TTS):**
  - **Model:** `gTTS` / `Bark` / `MeloTTS`
  - **Purpose:** Converts the LLM's text responses back into natural-sounding speech for accessibility.

---

## 6. Infrastructure & Deployment
The entire stack is designed to be hardware-agnostic and highly portable.

- **Docker & Docker Compose:** 
  - Every component (Frontend, Backend, PostgreSQL, Qdrant) is containerized.
  - **Multi-Stage Builds** are used to keep production image sizes small.
  - **Layer Caching** ensures fast rebuilds during development.
  - **Volume Mounts** are heavily utilized so that the 5GB+ ML models do not need to be downloaded every time the container restarts.
- **Nginx (Reverse Proxy):** Routes incoming internet traffic, manages SSL termination, and balances loads between the client and server instances.

---

## 7. Core Technology Stack Diagram
```mermaid
graph TD
    classDef frontend fill:#3b82f6,stroke:#1e3a8a,stroke-width:2px,color:#fff;
    classDef backend fill:#10b981,stroke:#047857,stroke-width:2px,color:#fff;
    classDef database fill:#f59e0b,stroke:#b45309,stroke-width:2px,color:#fff;
    classDef ai fill:#8b5cf6,stroke:#4c1d95,stroke-width:2px,color:#fff;
    classDef infra fill:#64748b,stroke:#334155,stroke-width:2px,color:#fff;

    subgraph Frontend [UI Layer]
        NextJS[Next.js 14]:::frontend
        Tailwind[Tailwind CSS]:::frontend
        Axios[Axios]:::frontend
    end

    subgraph Backend [Server Layer]
        FastAPI[FastAPI]:::backend
        SQLAlchemy[SQLAlchemy ORM]:::backend
        PyMuPDF[PyMuPDF / Chunking]:::backend
    end

    subgraph Storage [Database Layer]
        Postgres[(PostgreSQL)]:::database
        Qdrant[(Qdrant Vector DB)]:::database
    end

    subgraph ML [Local AI Models]
        Llama[Llama-3.1 8B GGUF]:::ai
        Whisper[OpenAI Whisper ASR]:::ai
        MiniLM[Sentence Transformers]:::ai
    end

    subgraph Deployment [Infrastructure]
        Docker[Docker Compose]:::infra
        Nginx[Nginx Proxy]:::infra
    end

    %% Data Flow
    NextJS -- HTTP/REST --> Nginx
    Nginx --> FastAPI
    
    FastAPI -- Structured Data --> Postgres
    FastAPI -- Vector Embeddings --> Qdrant
    
    FastAPI -- Document Processing --> PyMuPDF
    PyMuPDF -- Text Chunks --> MiniLM
    MiniLM -- Vectors --> Qdrant
    
    FastAPI -- Audio Processing --> Whisper
    FastAPI -- Chat Inference --> Llama
    Qdrant -- Context Retrieval --> Llama
```

---
*Report generated automatically by D-MRSCE Documentation Engine.*
