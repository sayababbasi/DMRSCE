# Figure 5.10: Deployment Architecture of the Deep Multimodal Retrieval Summarization Chat Engine (D-MRSCE)

The Deployment Architecture explicitly maps the Dockerized container orchestration defined within the system's `docker-compose.yml`. It ensures high resiliency and isolated environment execution by deploying the system across four specialized Docker containers communicating securely over an isolated, bridged Docker network (`dmrce_network`).

## Deployment Architecture Model

```mermaid
graph TB
    %% Styling
    classDef container fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,shape:box;
    classDef volume fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px,shape:cylinder;
    classDef network fill:#fff3e0,stroke:#d35400,stroke-width:2px,shape:hexagon;

    %% Network
    NET((Bridge Network:<br>dmrce_network)):::network

    %% Host Expose
    User[End-User Browser] -->|HTTP:3000| Frontend
    ExtAPI[External APIs] -.->|HTTP:8000| Backend

    subgraph Docker Host Environment
        %% Containers
        Frontend[Frontend Container<br>dmrsce-frontend:latest]:::container
        Backend[Backend Container<br>dmrsce-backend:latest]:::container
        Qdrant[Qdrant Container<br>qdrant/qdrant:latest]:::container
        Postgres[Database Container<br>postgres:15-alpine]:::container

        %% Volumes
        V_NodeModules[(frontend_node_modules)]:::volume
        V_Models[(Local /models)]:::volume
        V_Data[(Local /data)]:::volume
        V_Qdrant[(qdrant_data)]:::volume
        V_Postgres[(db_data)]:::volume

        %% Network Connections
        Frontend --- NET
        Backend --- NET
        Qdrant --- NET
        Postgres --- NET

        %% Volume Mounts
        Frontend === V_NodeModules
        Backend === V_Models
        Backend === V_Data
        Qdrant === V_Qdrant
        Postgres === V_Postgres
        
        %% Dependencies
        Frontend -.->|Depends On| Backend
        Backend -.->|Depends On| Postgres
        Backend -.->|Depends On| Qdrant
    end
```

## Detailed Deployment Configuration

Based exactly on the project's native `docker-compose.yml` infrastructure, the system leverages container resiliency (`restart: always` policies) and isolates workloads as follows:

1. **`frontend` Container**
   - **Image:** `dmrsce-frontend:latest` (Target: dev).
   - **Role:** Exposes the Next.js UI to the host machine on Port `3000`.
   - **Networking:** Relies on the `dmrce_network` bridge and explicitly waits for the `backend` to initialize via `depends_on`.
   - **Volumes:** Mounts the host `./frontend` directory and caches dependencies securely inside the `frontend_node_modules` volume.

2. **`backend` Container**
   - **Image:** `dmrsce-backend:latest` (Target: dev).
   - **Role:** Serves the FastAPI REST API, exposing Port `8000` to the host environment.
   - **Networking:** Bridges to the internal `dmrce_network` to securely resolve local DNS hostnames (`db` and `qdrant`).
   - **Volumes:** Mounts critical local persistent storage for heavy AI operations, including `./models` (local LLaMA/Whisper weights) and `./data`.

3. **`qdrant` Container**
   - **Image:** `qdrant/qdrant:latest`.
   - **Role:** Functions as the local Vector Database running directly in RAM. Exposes REST Port `6333` and gRPC Port `6334`.
   - **Volumes:** Binds to the persistent `qdrant_data` Docker volume, preventing the loss of semantic vectors during container restarts.

4. **`db` Container**
   - **Image:** `postgres:15-alpine`.
   - **Role:** Acts as the highly optimized relational datastore. Exposes standard Port `5432`.
   - **Volumes:** Binds to the persistent `db_data` Docker volume, strictly guaranteeing user credentials, active tokens, and relational metadata survive unexpected host shutdowns.
