# Figure 4.1: Use Case Diagram of the Deep Multimodal Retrieval Summarization Chat Engine (D-MRSCE)

The Use Case Diagram defines the functional scope of the D-MRSCE system from an external perspective. It explicitly maps the primary interaction pathways available to the two primary actors (the End-User and the System Administrator) against the core system boundaries established in the Software Requirements Specification (SRS).

## Use Case Diagram Model

```mermaid
flowchart LR
    %% Styling
    classDef actor fill:#fce4ec,stroke:#d81b60,stroke-width:2px;
    classDef usecase fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,shape:ellipse;
    classDef system fill:#fafafa,stroke:#bdbdbd,stroke-width:2px;

    %% Actors
    User((<b>End-User</b><br>Academic / Student)):::actor
    Admin((<b>System Admin</b><br>Deployment Engineer)):::actor

    %% System Boundary
    subgraph SystemBoundary [D-MRSCE Application Boundary]
        direction TB
        
        %% End-User Use Cases
        UC1([Upload PDF Document]):::usecase
        UC2([Import YouTube URL]):::usecase
        UC3([Submit Analytical Chat Query]):::usecase
        UC4([Trigger Audio Synthesis TTS]):::usecase
        UC5([Manage Session History]):::usecase
        
        %% Admin Use Cases
        UC6([Configure Local Model Weights]):::usecase
        UC7([Monitor Container Health]):::usecase
        
        %% Internal Includes (Extensions)
        UC1 -.->|<<includes>>| ExtractText([Extract & Vectorize Text]):::usecase
        UC2 -.->|<<includes>>| ExtractAudio([Transcribe & Vectorize Audio]):::usecase
        UC3 -.->|<<includes>>| RAG([Execute RAG Inference]):::usecase
    end

    %% Actor to Use Case Mappings
    User --> UC1
    User --> UC2
    User --> UC3
    User --> UC4
    User --> UC5
    
    Admin --> UC6
    Admin --> UC7
```

## Detailed Actor & Interaction Instructions

Based directly on the `Section 4.2 Overall Description` and `Product Functions`, the system strictly limits functional access based on the technical archetypes of the users interacting with the application:

1. **Primary Actor: The End-User**
   - **Profile:** Knowledge workers, academic researchers, and students with low-to-moderate technical expertise interacting exclusively via the Next.js graphical interface.
   - **Primary Use Cases:**
     - **Upload PDF / Import YouTube URL:** The user initiates multimodal ingestion, which automatically triggers the system's internal text extraction and semantic embedding generation (`<<includes>>` processes).
     - **Submit Analytical Chat Query:** The user submits a natural language question. This triggers the localized Vector Similarity Searching and Generative Summarization pipelines to construct a highly factual response.
     - **Trigger Audio Synthesis:** The user interacts with the UI to request an auditory `.wav` playback of the generated AI summary.
     - **Manage Session History:** The user securely navigates their past conversational states stored within the PostgreSQL database.

2. **Secondary Actor: The System Administrator**
   - **Profile:** Deployment engineers and developers with advanced technical knowledge concerning Docker, Linux environments, and Python virtual deployment.
   - **Primary Use Cases:**
     - **Configure Local Model Weights:** The admin manually orchestrates the pre-downloading and structural mapping of the `.gguf` LLaMA weights and Whisper binaries onto the host machine's physical hardware prior to launch.
     - **Monitor Container Health:** The admin utilizes shell terminal access to oversee the Docker Compose network, verifying FastAPI REST logs, database migrations, and VRAM utilization to prevent localized hardware crashes.
