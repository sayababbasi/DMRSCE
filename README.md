# DM-RSCE: Dynamic Multi-Modal Research Synthesis and Content Enrichment

DM-RSCE is a comprehensive research tool designed to synthesize information from various sources including PDFs and YouTube videos, providing intelligent summaries, AI-powered chat interactions, and text-to-speech capabilities.

## 🚀 Features

- **Multi-Modal Synthesis**: Extract and synthesize knowledge from PDFs and YouTube transcripts.
- **AI Chat Interface**: Interactive chat powered by LLaMA (running locally).
- **Speech-to-Text**: Real-time transcription using OpenAI Whisper.
- **Text-to-Speech**: High-quality audio generation using MeloTTS/GTTS.
- **Vector Search**: Efficient document retrieval using Qdrant.
- **Dockerized Environment**: One-command setup for the entire stack.

## 🛠️ Tech Stack

- **Frontend**: Next.js, Tailwind CSS, TypeScript
- **Backend**: FastAPI, Python
- **Database**: PostgreSQL (Relational), Qdrant (Vector)
- **AI Models**: LLaMA 3.1, Whisper, Sentence-Transformers

## 📋 Prerequisites

- [Docker](https://www.docker.com/products/docker-desktop/) and Docker Compose
- [Node.js](https://nodejs.org/) (for local frontend development)
- [Python 3.10+](for local backend development)

## ⚙️ Setup & Installation

### Option 1: Docker (Recommended)

The easiest way to get DM-RSCE running is using Docker Compose.

1.  **Clone the repository**:
    ```bash
    git clone https://github.com/your-username/DMRSCE-main.git
    cd DMRSCE-main
    ```

2.  **Environment Variables**:
    Copy the example environment files:
    ```bash
    cp .env.example .env
    cp backend/.env.example backend/.env
    ```

3.  **Build and Run**:
    ```bash
    docker-compose up -d
    ```
    If you update `requirements.txt`, `package.json`, or any Dockerfile, rebuild images:
    ```bash
    docker-compose build
    docker-compose up -d
    ```

4.  **Access the application**:
    - Frontend: `http://localhost:3000`
    - Backend API: `http://localhost:8000/docs`

### Option 2: Local Development

For manual setup, please refer to the individual `README` files in `backend/` and `frontend/` directories.

## 📖 Usage

1.  **Upload Documents**: Go to the dashboard and upload your PDF files.
2.  **Process YouTube Videos**: Provide a YouTube URL to extract transcripts and key insights.
3.  **Chat with AI**: Ask questions about your documents in the chat interface.
4.  **Listen to Summaries**: Generate audio versions of the research synthesis.

## 📄 License
All rights reserved and strictly prohibit unauthorized copying, modification, or distribution.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

---
*Created as part of the Final Year Project (FYP).*



