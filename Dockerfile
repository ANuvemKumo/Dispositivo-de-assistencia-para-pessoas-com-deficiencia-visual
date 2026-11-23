FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATA_DIR=/app/data \
    CMAKE_BUILD_PARALLEL_LEVEL=1

# Face identification is part of the backend, so install it in the standard image.
ARG INSTALL_FACE_RECOGNITION=1

WORKDIR /app

# OpenCV needs the shared graphics libraries; eSpeak NG provides Portuguese
# phonemes for the neural Kokoro voice.
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    curl \
    libgl1 \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender1 \
    espeak-ng \
    tesseract-ocr \
    tesseract-ocr-por \
    tesseract-ocr-eng \
    && rm -rf /var/lib/apt/lists/*

# Bundle Kokoro's quantized CPU model and the available voice embeddings so the
# first speech request does not need to download model files at runtime.
RUN mkdir -p /app/models \
    && curl -fL --retry 3 \
      https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/kokoro-v1.0.int8.onnx \
      -o /app/models/kokoro-v1.0.int8.onnx \
    && curl -fL --retry 3 \
      https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/voices-v1.0.bin \
      -o /app/models/voices-v1.0.bin

COPY requirements.txt ./requirements.txt
COPY requirements-face-recognition.txt ./requirements-face-recognition.txt
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt \
    && if [ "$INSTALL_FACE_RECOGNITION" = "1" ]; then \
         apt-get update \
         && apt-get install -y --no-install-recommends build-essential cmake \
         && pip install --no-cache-dir -r requirements-face-recognition.txt; \
       fi \
    && rm -rf /var/lib/apt/lists/*

COPY . .
RUN mkdir -p /app/data/images/test /app/data/faces /app/data/audio /app/data/database

EXPOSE 8000 8550

CMD ["sh", "-c", "uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
