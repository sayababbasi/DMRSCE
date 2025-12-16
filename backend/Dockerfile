# Python 3.10 slim version
FROM python:3.10-slim

# Working directory
WORKDIR /app

# System dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    ffmpeg \
    libsndfile1 \
    && rm -rf /var/lib/apt/lists/*

# Sirf requirements copy kar rahe hain (Code copy nahi kar rahe)
COPY requirements.txt .

# Dependencies install kar rahe hain
RUN pip install --no-cache-dir -r requirements.txt

# Container chalne par sirf list show karega ke kya install hua hai
CMD ["pip", "list"]
