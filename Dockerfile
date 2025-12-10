FROM python:3.11-slim

LABEL maintainer="your.email@example.com"
LABEL description="UK Fast Geotag - Ukrainian NER Model"
LABEL version="2.0.0"

RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace

COPY requirements.txt .

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

RUN python -m spacy download uk_core_news_sm || true

COPY . .

RUN mkdir -p assets corpus training packages

RUN chmod +x scripts/*.py

ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/workspace

CMD ["/bin/bash"]