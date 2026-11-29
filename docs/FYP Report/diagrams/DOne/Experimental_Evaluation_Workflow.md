# Figure 7.1: Experimental Evaluation Workflow of the D-MRSCE System

The Experimental Evaluation Workflow formally maps the quantitative and qualitative testing methodology executed to validate the D-MRSCE system. It illustrates how the localized AI models were benchmarked against extreme processing workloads on consumer-grade hardware to prove the system satisfies the targeted Quality of Service (QoS) requirements.

## Experimental Evaluation Workflow Model

```mermaid
flowchart TD
    %% Styling
    classDef hardware fill:#eceff1,stroke:#607d8b,stroke-width:2px;
    classDef metric fill:#fff3e0,stroke:#d35400,stroke-width:2px,shape:note;
    classDef test fill:#e0f7fa,stroke:#00838f,stroke-width:2px,shape:rect;
    classDef finding fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px;

    subgraph Hardware Environment [Dedicated Local Test Workstation]
        HW[<b>Consumer Hardware Profile</b><br>NVIDIA RTX 3060 12GB VRAM<br>Intel Core i7 Processor<br>32GB DDR4 RAM]:::hardware
    end

    subgraph Evaluation Pipeline [Performance & Latency Evaluation]
        direction TB
        
        Test1[1. Audio Transcription Velocity Test]:::test
        Test2[2. Vector Retrieval Latency Test]:::test
        Test3[3. Generative Inference Throughput Test]:::test
        
        HW -->|CUDA / CPU Allocation| Test1
        HW -->|RAM Processing| Test2
        HW -->|VRAM Quantization| Test3
        
        M1[<b>Whisper ASR Result</b><br>30-min Video transcribed in 2m15s<br>13:1 Processing Velocity Ratio]:::metric
        M2[<b>Qdrant DB Result</b><br>50,000 distinct arrays indexed<br>Top-5 chunks retrieved in <45ms]:::metric
        M3[<b>LLaMA 3.1 8B Result</b><br>Time-To-First-Token: 1.2s<br>Throughput: 28 Tokens Per Second]:::metric
        
        Test1 --> M1
        Test2 --> M2
        Test3 --> M3
    end

    subgraph Comparative Validation [Empirical Findings & Discussion]
        F1[<b>Data Sovereignty Validated</b><br>Network packets confirmed 100%<br>localhost loopback. Zero cloud leakage.]:::finding
        F2[<b>Hallucination Mitigated</b><br>Qdrant contextual chunking successfully prevents<br>the standard 'Lost in the Middle' LLM syndrome.]:::finding
        
        M1 --> F1
        M2 --> F2
        M3 --> F2
    end
```

## Detailed Evaluation Breakdown

Based directly on the empirical data tracked in `Chapter 7: Results and Discussion`, the system proved highly performant under the following evaluation constraints:

1. **Hardware Stress Testing**
   - The application was intentionally evaluated on upper-mid-range hardware (RTX 3060 12GB VRAM) rather than industrial server clusters. This strictly validated the efficiency of the quantization (`Q4_K_M`) and memory-mapping bindings. Attempting FP16 full precision immediately triggered an expected Out-Of-Memory exception, proving extreme quantization is structurally mandatory.

2. **Quantitative Performance Metrics**
   - **Transcription:** OpenAI Whisper exponentially exceeded the 3:1 baseline, completing a 30-minute academic YouTube lecture transcription in exactly 2 minutes and 15 seconds.
   - **Semantic Search:** Populating the Qdrant database with 50,000 vector representations (roughly 2,000 pages of text) yielded a negligible search latency of `< 45 milliseconds`, proving database operations do not bottleneck the pipeline.
   - **Generation:** Generative throughput stabilized at `28 Tokens Per Second`, allowing users to comfortably read the synthesized markdown in real-time as it streams directly into the Next.js UI.

3. **Qualitative Validations**
   - **Data Sovereignty:** Comparative analysis against cloud frameworks (e.g., ChatGPT) confirmed the system's absolute data privacy. Zero external outbound generative requests were transmitted over the network interface.
   - **Accuracy Improvement:** By evaluating massive 100-page texts, the system proved that providing only the Top-K mathematically relevant chunks rigidly prevents the standard "Lost in the Middle" syndrome typically suffered by naive cloud LLMs.
