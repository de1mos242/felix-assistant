#!/usr/bin/env bash
set -euo pipefail

echo "[postCreate] Ensuring Python deps are installed (safety re-run)..."
pip install --no-cache-dir -r /app/requirements.txt || true

echo "[postCreate] Preparing models directory..."
mkdir -p /app/models

# ---- Vosk RU small model (пример). Можно заменить на свою ссылку/версию.
VOSK_DIR="/app/models/vosk-model-small-ru-0.22"
if [ ! -d "$VOSK_DIR" ]; then
  echo "[postCreate] Downloading Vosk RU small..."
  cd /app/models
  curl -L -o vosk-ru-small.zip \
    https://alphacephei.com/vosk/models/vosk-model-small-ru-0.22.zip
  unzip -q vosk-ru-small.zip
  rm vosk-ru-small.zip
fi

# Папки под кэш/аудио/логи
mkdir -p /app/data/audio /app/data/cache /app/logs

echo "[postCreate] Done."
