# Figure 7.4: Generative Inference Performance of LLaMA 3.1

The Generative Inference Performance diagram actively maps the computational execution efficiency of the strictly localized Large Language Model. By benchmarking the 8-Billion parameter LLaMA 3.1 engine against Time-to-First-Token (TTFT) and throughput metrics, the system mathematically proves that real-time response generation is viable on consumer-grade hardware without requiring external cloud GPU access.

## Generative Inference Model

```mermaid
flowchart LR
    %% Styling
    classDef input fill:#e1bee7,stroke:#8e44ad,stroke-width:2px,shape:rect;
    classDef llm fill:#fce4ec,stroke:#d81b60,stroke-width:2px,shape:circle;
    classDef metric fill:#fff3e0,stroke:#d35400,stroke-width:2px,shape:rect;
    classDef hardware fill:#eceff1,stroke:#607d8b,stroke-width:2px,shape:cylinder;

    InPrompt[<b>RAG Prompt Payload</b><br>Top-K Context + User Query]:::input
    
    subgraph Inference Evaluation [Local Hardware Evaluation]
        direction TB
        VRAM[(<b>RTX 3060: 12GB VRAM</b><br>Hardware Boundary)]:::hardware
        Engine((<b>LLaMA 3.1 Instruct (8B)</b><br>llama-cpp-python Binding<br>4-bit Quantization: Q4_K_M)):::llm
        
        VRAM -.- Engine
    end
    
    M1[<b>TTFT Metric</b><br>Time-to-First-Token:<br>1.2 Seconds Latency]:::metric
    M2[<b>Throughput Metric</b><br>Streaming Velocity:<br>28 Tokens Per Second (TPS)]:::metric

    InPrompt -->|Initiates Execution| Engine
    Engine -->|Measures Initial Delay| M1
    Engine -->|Measures Output Speed| M2
```

## Detailed Metric Validation Instructions

Based strictly on the testing data recorded in Section `7.2.3 Generative Inference (LLaMA 3.1)`, the localized language model was heavily optimized to overcome intrinsic hardware limitations:

1. **Hardware Limitations and Quantization Solutions**
   - The primary limiting factor of local generation is Video RAM (VRAM). Loading an unquantized (FP16) 8-Billion parameter neural network immediately causes an Out-Of-Memory (OOM) exception on standard 12GB consumer GPUs.
   - To resolve this, the system evaluates the model utilizing a specific `Q4_K_M` (4-bit) quantization schema via the `llama.cpp` wrapper. This mathematically compresses the tensor weights, successfully mapping the massive model cleanly inside the physical 12GB boundary.

2. **Time-To-First-Token (TTFT)**
   - **Metric**: The absolute delay recorded between the user submitting the query and the exact millisecond the first synthesized text token is returned to the UI.
   - **Result**: The localized engine consistently achieved a TTFT of **1.2 seconds**. This exceptionally low delay guarantees immediate cognitive feedback for the end-user, mimicking the responsiveness of massive commercial cloud clusters.

3. **Tokens Per Second (TPS) Throughput**
   - **Metric**: The stabilized generative velocity calculating how fast the model generates subsequent strings.
   - **Result**: Operating exclusively via CUDA acceleration, the system stabilized at an output rate of **28 Tokens Per Second (TPS)**. 
   - **Conclusion**: A throughput of 28 TPS heavily outpaces standard human reading speed. By utilizing Server-Sent Events (SSE) to stream these tokens directly to the Next.js UI, the system effectively eliminates any perceived processing latency, proving that 100% localized, offline generation is fully viable.
