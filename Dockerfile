# Multi-stage Dockerfile for Qwen Image Generator
# Supports both GPU mode (local inference) and API mode (cloud APIs)

# ==============================================================================
# API MODE - Lightweight image (no GPU required)
# ==============================================================================
FROM python:3.11-slim AS api-mode

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy only API requirements
COPY requirements-api.txt .
RUN pip install --no-cache-dir -r requirements-api.txt

# Copy source code
COPY src/ ./src/

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

# Create outputs directory
RUN mkdir -p outputs

# Expose port for web UI
EXPOSE 7860

# Default command - run WebUI
CMD ["python", "src/webui.py"]

# ==============================================================================
# GPU MODE - Full image with CUDA support
# ==============================================================================
FROM nvidia/cuda:11.8-cudnn8-runtime-ubuntu22.04 AS gpu-mode

WORKDIR /app

# Install Python and system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3.11 \
    python3.11-venv \
    python3-pip \
    git \
    curl \
    libgl1-mesa-glx \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/* \
    && ln -s /usr/bin/python3.11 /usr/bin/python

# Upgrade pip
RUN pip install --no-cache-dir --upgrade pip

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install diffusers from git for latest Qwen support
RUN pip install --no-cache-dir git+https://github.com/huggingface/diffusers

# Copy source code
COPY src/ ./src/

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV HF_HOME=/app/.cache/huggingface

# Create directories
RUN mkdir -p outputs .cache/huggingface

# Expose port for web UI
EXPOSE 7860

# Default command
CMD ["python", "src/cli.py", "--help"]

# ==============================================================================
# WEBUI MODE - GPU mode with Gradio web interface
# ==============================================================================
FROM gpu-mode AS webui-mode

# Expose Gradio port
EXPOSE 7860

# Run web UI
CMD ["python", "src/webui.py"]
