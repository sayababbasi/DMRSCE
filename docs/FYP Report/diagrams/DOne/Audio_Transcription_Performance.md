# Figure 7.2: Audio Transcription Performance using Whisper

The Audio Transcription Performance diagram models the empirical validation of the D-MRSCE system's Speech-to-Text capabilities. By benchmarking the localized OpenAI Whisper model (Medium tier) against heavy academic workloads, the system mathematically proves its compliance with—and significant over-performance of—the baseline Quality of Service (QoS) requirements.

## Transcription Performance Model

```mermaid
flowchart LR
    %% Styling
    classDef target fill:#ffe0b2,stroke:#f39c12,stroke-width:2px,shape:rect;
    classDef result fill:#c8e6c9,stroke:#27ae60,stroke-width:2px,shape:rect;
    classDef data fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,shape:cylinder;

    InAudio[(<b>Test Payload</b><br>30-Minute Academic Lecture<br>.m4a Media Stream)]:::data
    
    subgraph QoS Baseline [System Requirements Specification]
        Target[<b>Target Velocity Ratio</b><br>3:1 Processing Speed<br>Maximum Expected Time: 10m 00s]:::target
    end
    
    subgraph Empirical Hardware Execution [NVIDIA RTX 3060 via CUDA]
        Actual[<b>Actual Evaluated Ratio</b><br>13:1 Processing Speed<br>Actual Processing Time: 2m 15s]:::result
    end
    
    InAudio -->|Evaluated Against| Target
    InAudio -->|Transcribed By| Actual
    
    Actual -.->|Empirical Performance<br>Exceeds Target by >400%| Target
```

## Detailed Performance Metric Instructions

Based rigorously on the testing data compiled in Section `7.2.1 Audio Transcription Velocity`, the Whisper engine demonstrates extreme computational efficiency due to localized hardware acceleration:

1. **The Test Payload**
   - The system was intentionally stressed using a 30-minute unstructured academic YouTube lecture. The `yt-dlp` tool was utilized to extract the continuous `.m4a` audio stream to feed the neural network.

2. **The QoS Baseline Requirement**
   - As established in the Chapter 4 Requirements, the system was legally bound to a **3:1 transcription baseline**. For a 30-minute video, the absolute maximum allowable processing time to prevent severe User Interface bottlenecking was calculated at 10 minutes.

3. **The Empirical Execution Results**
   - Executing the Whisper Medium model via the workstation's NVIDIA RTX 3060 (12GB VRAM) leveraging native CUDA acceleration yielded near-instantaneous mapping.
   - The entire 30-minute lecture was completely transcribed and precisely timestamped in exactly **2 minutes and 15 seconds**.

4. **Conclusion**
   - This test established a definitive transcription velocity ratio of **13:1**, effectively processing 13 minutes of raw audio for every 1 minute of computational time. The architecture thereby exceeds its required QoS baseline by more than 400%, guaranteeing the UI remains highly responsive during extreme ingestion workloads.
