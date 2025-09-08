# Base image with CUDA for GPU
FROM nvidia/cuda:12.2.0-runtime-ubuntu22.04

# Install dependensies
RUN apt-get update && apt-get install -y \
    python3.10 \
    python3-pip \
    ffmpeg \
    git \
    && rm -rf /var/lib/apt/lists/*

# Install faster-whisper with GPU support and FastAPI
RUN pip install --no-cache-dir faster-whisper[ct2-cuda] fastapi uvicorn

# App code
WORKDIR /app
COPY app.py /app/app.py

# Run server FastAPI with Uvicorn
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "80"]