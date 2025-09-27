# Lightweight and stable base; works on amd64 and arm64
FROM python:3.11-slim

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# System dependencies:
# - portaudio/libasound/libsndfile: for sounddevice/audio I/O
# - ffmpeg: in case of audio conversion/tts
# - espeak-ng: simple TTS for debugging (optional)
# - build-essential: building wheels when necessary
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    git curl ca-certificates \
    portaudio19-dev libasound2 libasound2-dev alsa-utils alsa-tools \
    libsndfile1 \
    ffmpeg \
    espeak-ng \
 && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Dependencies first, so they get cached
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# Non-privileged user
RUN useradd -ms /bin/bash appuser
USER appuser

# Put your code here (main.py etc.)
# COPY . /app

# Default - just active shell; override in docker run / compose
CMD ["bash"]
