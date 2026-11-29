# DMRSCE Box-and-Line Diagrams

Here are a few variations of the box-and-line diagram for the **DM-RSCE** (Dynamic Multi-Modal Research Synthesis and Content Enrichment) project, designed for your documentation. They capture the system architecture and business logic similar to the reference provided.

## 1. High-Level Architectural Diagram
This diagram focuses on the core system components as defined in your Docker setup and README.

```mermaid
graph TD
    classDef default fill:#e6e6e6,stroke:#333,stroke-width:1px,color:#000,shadow:true;
    
    UI[Frontend / User Interface] --- Backend[Backend API / Core Logic]
    
    Backend --- Ingestion[Content Ingestion<br>PDF & YouTube]
    Backend --- AI[AI Processing Engine<br>LLaMA, Whisper, TTS]
    Backend --- DB[Relational Database<br>PostgreSQL]
    Backend --- VectorDB[Vector Knowledge Base<br>Qdrant]
```

## 2. Business Process & Concept Diagram
This diagram focuses on the abstract business components (what the system actually *does*), which is typically what box-and-line diagrams are used for during the analysis phase.

```mermaid
graph LR
    classDef default fill:#e6e6e6,stroke:#333,stroke-width:1px,color:#000,shadow:true;
    
    Source[Data Sources<br>PDF / Video] --- Ingest[Document Manager & Ingestion]
    Ingest --- Synthesis[Knowledge Synthesis Engine]
    Synthesis --- Chat[AI Chat Interface]
    Synthesis --- Storage[Data & Vector Storage]
    Synthesis --- Audio[Audio Generation<br>Speech-to-Text / TTS]
```

## 3. Structural Match to Reference
This layout closely matches the structural layout of your reference image (Catalog -> Cart -> Checkout, etc.), adapted to your project's flow.

```mermaid
graph TD
    classDef default fill:#e6e6e6,stroke:#333,stroke-width:1px,color:#000,shadow:true;

    Auth[User Authentication] --- UI[User Dashboard]
    UI --- Core[Core API Processor]
    
    Core --- DB[Metadata Storage]
    Core --- AI[AI Models / LLaMA]
    Core --- Ingest[Multi-Modal Processor]
```
