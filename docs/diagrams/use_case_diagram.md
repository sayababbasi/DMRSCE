# Use Case Diagram

```mermaid
graph LR
    %% Actors
    User((Registered User))
    Admin((System Admin))
    
    %% Use Cases
    subgraph DMRSCE_System
        UC1([Upload PDF Document])
        UC2([Provide YouTube URL])
        UC3([View Processed Documents])
        UC4([Chat with Document])
        UC5([Generate Document Summary])
        UC6([Listen to Summary - TTS])
        UC7([Login / Register])
        
        UC8([Manage Users])
        UC9([View System Metrics])
        
        %% Internal processes
        UC10([Extract Text])
        UC11([Download Audio & Transcribe])
        UC12([Generate Embeddings & Index in Qdrant])
    end
    
    %% Relationships
    User --> UC7
    User --> UC1
    User --> UC2
    User --> UC3
    User --> UC4
    User --> UC5
    User --> UC6
    
    Admin --> UC7
    Admin --> UC8
    Admin --> UC9
    
    %% Inclusions (Automated internal steps)
    UC1 -.->|includes| UC10
    UC10 -.->|includes| UC12
    
    UC2 -.->|includes| UC11
    UC11 -.->|includes| UC12
```
