# Figure 5.15: Level 2 Data Flow Diagram for Media Ingestion

The Level 2 Data Flow Diagram for Media Ingestion structurally decomposes Process 1.0 from Diagram 0. It provides a microscopic view of how the FastAPI backend handles distinct, unformatted multimodal data types (static text versus streaming audio) by processing them through entirely different computational pathways before mathematically converging them into a unified semantic text stream.

## Level 2 Data Flow Diagram Model (Process 1.0 Explosion)

```mermaid
flowchart LR
    classDef process fill:#fff3e0,stroke:#d35400,stroke-width:2px,shape:circle;
    
    In1[Raw PDF File] --> P1_1
    In2[YouTube URL] --> P1_2
    
    P1_1((1.1<br>Parse PDF<br>via PyMuPDF)):::process
    P1_2((1.2<br>Download Media<br>via yt-dlp)):::process
    P1_3((1.3<br>Transcribe Audio<br>via Whisper)):::process
    P1_4((1.4<br>Sanitize Text<br>Stream)):::process

    P1_2 -->|Raw Audio| P1_3
    P1_1 -->|Unformatted Text| P1_4
    P1_3 -->|Timestamped Transcript| P1_4
    
    P1_4 --> Out1[Unified Text Output to Process 2.0]
```

## Detailed Sub-Process Logic

Based specifically on the internal backend mechanics outlined in the project's documentation, the Media Ingestion process explodes into the following functional primitives:

1. **Sub-Process 1.1 (Parse PDF via PyMuPDF)**
   - **Input**: Receives the `Raw PDF File` binary directly from the End-User payload.
   - **Action**: PyMuPDF iterates through the file structure, extracting all readable string literals block-by-block.
   - **Output**: Pushes `Unformatted Text` directly into the final sanitization sub-process.

2. **Sub-Process 1.2 (Download Media via yt-dlp)**
   - **Input**: Receives the string `YouTube URL` provided by the End-User.
   - **Action**: Initializes a subprocess executing `yt-dlp` to asynchronously pull the best audio-only format available from the external YouTube servers.
   - **Output**: Generates a local `Raw Audio` byte stream, passing it sequentially to the neural transcription engine.

3. **Sub-Process 1.3 (Transcribe Audio via Whisper)**
   - **Input**: Receives the `Raw Audio` stream from Sub-Process 1.2.
   - **Action**: Executes the locally hosted OpenAI Whisper ASR (Automatic Speech Recognition) neural network. It processes the audio chunks mathematically, detecting linguistic patterns.
   - **Output**: Generates a heavily structured `Timestamped Transcript` (Text), effectively converting the audio modality into a text modality, and passes it forward.

4. **Sub-Process 1.4 (Sanitize Text Stream)**
   - **Input**: Simultaneously accepts both the `Unformatted Text` (from PDFs) and the `Timestamped Transcript` (from Videos).
   - **Action**: Acts as the convergence point. It programmatically cleanses the text, stripping out null characters, formatting inconsistencies, and excess whitespace to ensure mathematical uniformity.
   - **Output**: Releases the `Unified Text Output` cleanly out of the Process 1.0 boundary, forwarding it directly into Process 2.0 (Vectorize Data) for subsequent semantic indexing.
