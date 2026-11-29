FROM python:3.11-slim AS base

# Environment variables for Python
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Install system dependencies (cached unless Dockerfile changes)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    make \
    cmake \
    build-essential \
    python3-dev \
    ffmpeg \
    git \
    && rm -rf /var/lib/apt/lists/*

# ============================================
# Dependencies Stage: Install ALL Python packages
# This stage rebuilds ONLY when requirements.txt changes
# ============================================
FROM base AS dependencies

# Copy ONLY requirements file (for optimal layer caching)
COPY requirements.txt /tmp/requirements.txt

# Install large core ML dependencies first (for better caching)
# This layer is HUGE but only rebuilds when requirements.txt changes
RUN python -m pip install --no-cache-dir --default-timeout=1000 \
    numpy==1.26.4 \
    torch==2.1.0 \
    torchvision==0.16.0 \
    nvidia-cuda-nvrtc-cu12 \
    nvidia-cuda-runtime-cu12 \
    nvidia-cuda-cupti-cu12 \
    nvidia-cudnn-cu12 \
    nvidia-cublas-cu12 \
    nvidia-cufft-cu12 \
    nvidia-curand-cu12 \
    nvidia-cusolver-cu12 \
    nvidia-cusparse-cu12 \
    nvidia-nccl-cu12 \
    nvidia-nvtx-cu12 \
    triton==2.1.0

# Install setuptools (required for packages that build from source)
RUN python -m pip install --no-cache-dir setuptools wheel

# Install remaining Python dependencies from requirements.txt
RUN python -m pip install --no-cache-dir --default-timeout=10000 -r /tmp/requirements.txt

# ============================================
# Development Stage: For local development
# NO application code is copied - it's mounted via bind volume
# This stage NEVER rebuilds for code changes
# ============================================
FROM dependencies AS dev

WORKDIR /app

ENV PYTHONPATH=/app

EXPOSE 8000

# Code will be mounted from ./backend via docker-compose volume
# Hot reload enabled via --reload flag
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

# ============================================
# Production Stage: For deployment
# Application code IS baked into the image
# Only use this for actual deployment scenarios
# ============================================
FROM dependencies AS prod

WORKDIR /app

# Copy application code
COPY . .

ENV PYTHONPATH=/app

EXPOSE 8000

# Production mode (no reload)
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
