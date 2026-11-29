### 4.3.3 Quality of Service Requirements (Non-Functional Requirements)

To ensure the D-MRSCE software is practically viable for high-intensity research environments, it must adhere to strict Quality of Service (QoS) thresholds encompassing performance, security, and reliability.

#### 4.3.3.1 Performance Metrics
*   **Vector Retrieval Latency:** The Qdrant vector database SHALL execute Top-K cosine similarity searches and return the corresponding document chunks in under **500 milliseconds**, assuming a dataset of up to 100,000 embedded chunks.
*   **Audio Transcription Velocity:** Localized execution of OpenAI Whisper (via GPU CUDA) SHALL transcribe standard YouTube audio at a speed ratio of at least **3:1** (e.g., a 30-minute audio file must complete transcription in under 3 minutes).
*   **Generative Response Time:** The end-to-end latency from the moment a user submits a chat query to the generation of the first token via LLaMA 3.1 (Time-to-First-Token) SHALL NOT exceed **3 seconds** on GPU-accelerated hardware.
*   **Concurrent Connections:** The FastAPI backend SHALL utilize asynchronous `asyncio` loops to simultaneously manage at least **50 concurrent REST API requests** without resulting in HTTP 502 Bad Gateway timeouts.

#### 4.3.3.2 Security Baselines
*   **Data Sovereignty:** All document ingestion, chunking, and generative modeling MUST execute exclusively on the local host machine. The system SHALL NOT transmit raw PDF text, YouTube transcripts, or chat prompts to any third-party external API (such as OpenAI or Anthropic).
*   **Cryptographic Hashing:** All user passwords stored in the PostgreSQL database SHALL be irreversibly hashed utilizing the **Bcrypt** cryptographic algorithm with a high work factor.
*   **Stateless Authorization:** The system SHALL utilize JSON Web Tokens (JWT) for stateless session management, enforcing a maximum token expiration limit of **24 hours** to mitigate unauthorized session hijacking.

#### 4.3.3.3 Reliability and Operational Uptime
*   **Graceful Degradation:** In the event of a GPU failure or hardware incompatibility, the `llama-cpp-python` runtime SHALL automatically attempt to fall back to CPU execution rather than triggering a fatal system crash.
*   **Container Resiliency:** The Dockerized deployment architecture SHALL utilize `restart: unless-stopped` policies in the `docker-compose.yml` file to ensure the FastAPI and Qdrant instances automatically reboot following an unexpected host server restart.

### 4.3.4 Compliance
Due to its localized architecture, D-MRSCE inherently bypasses many of the legal vulnerabilities associated with cloud-based AI tools.
*   **GDPR and Data Privacy Compliance:** By strictly isolating the Vector Database (Qdrant) and LLM inference engine (LLaMA 3.1) from the public internet, D-MRSCE natively supports General Data Protection Regulation (GDPR) compliance. Users retain absolute ownership and control over their uploaded proprietary research and corporate documentation.

### 4.3.5 Design and Implementation Constraints
*   **Language and Frameworks:** The backend logic MUST be written in **Python 3.10+** to support advanced asynchronous typing. The frontend MUST utilize **Next.js 15** and **TypeScript** for strict type safety.
*   **Containerization:** The final application MUST be deployable via Docker and Docker Compose to mathematically eliminate "works-on-my-machine" environment discrepancies across different operating systems.
*   **Resource Bottlenecks:** System scalability is strictly constrained by hardware VRAM. Concurrent generative chat requests by multiple users cannot exceed the maximum batch-size capacity of the host GPU without introducing severe queuing latency.

## 4.4 Verification Matrix

To guarantee that the D-MRSCE software complies with the specified engineering requirements, the following Verification Matrix dictates the exact validation methodology applied to each core requirement.

**Verification Methods Definition:**
1.  **Test (T):** Execution of the software using defined test inputs to verify measurable outputs (e.g., PyTest automation).
2.  **Demonstration (D):** Visual observation of the software performing its intended function (e.g., UI walkthrough).
3.  **Analysis (A):** Evaluation of software metrics using analytical equipment (e.g., Latency benchmarking).
4.  **Inspection (I):** Manual review of source code, configuration files, or database schemas.

| Requirement ID | Requirement Description | Verification Method | Pass Criteria |
| :--- | :--- | :--- | :--- |
| **FR-1** | PDF Data Ingestion | Test (T) / Demo (D) | PyMuPDF successfully extracts text from a 100-page PDF; UI displays upload success. |
| **FR-2** | YouTube Media Extraction | Test (T) | `yt-dlp` successfully downloads an audio stream from a valid URL without HTTP 403 errors. |
| **FR-3** | Automatic Speech Recognition | Analysis (A) | Whisper generates a precise textual transcript mapping the exact audio duration. |
| **FR-4** | Semantic Vectorization | Inspection (I) | Sentence-Transformer outputs consistent 384-dimensional float arrays for text chunks. |
| **FR-5** | Vector Indexing | Analysis (A) / Test (T) | Qdrant API returns `status: ok` upon insertion; vector count matches total chunk count. |
| **FR-6** | RAG Query Execution | Demo (D) | Qdrant accurately returns the Top-5 semantically relevant chunks for a specific query. |
| **FR-7** | LLM Generative Response | Test (T) / Demo (D) | LLaMA 3.1 synthesizes a conversational answer explicitly containing facts from the retrieved chunks. |
| **FR-8** | Text-to-Speech (MeloTTS) | Demo (D) | The UI successfully plays back a generated `.wav` file matching the LLM text output. |
| **FR-9** | JWT Authentication | Test (T) / Inspection (I) | Unauthorized API calls lacking a valid Bearer Token strictly return `HTTP 401 Unauthorized`. |
| **QoS-1** | Vector Retrieval Latency | Analysis (A) | API latency logs confirm Qdrant search execution under 500ms. |
| **QoS-2** | Data Sovereignty | Inspection (I) | Network monitoring confirms zero outgoing HTTP requests to external LLM APIs during inference. |

## 4.5 Appendixes
Comprehensive architectural diagrams mapping these system limits—including the Box-and-Line Diagram, Unified Modeling Language (UML) structural maps, and Data Flow Diagrams (DFDs)—are systematically detailed in Chapter 5 and appended in the formal **Appendices (Appendix A and B)** at the conclusion of this document.

<div style="page-break-after: always;"></div>
