# Hugging Face Spaces (Docker, free CPU) demo image.
# Clones the public repository at build time and pre-downloads both models.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/app/.cache/huggingface \
    FND_HOST=0.0.0.0 \
    FND_PORT=7860 \
    FND_DEBUG=false \
    FND_ENABLE_LEGACY=false \
    FND_ENABLE_AI_CHECK=true

RUN apt-get update \
    && apt-get install -y --no-install-recommends git build-essential libxml2-dev libxslt1-dev \
    && rm -rf /var/lib/apt/lists/*

RUN git clone --depth 1 https://github.com/rdxhemadri/Fake-News-Detection-System.git /app
WORKDIR /app

RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch \
    && pip install --no-cache-dir -r requirements-ml.txt

# Cache both models in the image so the first user request is fast.
RUN python -c "from transformers import pipeline; pipeline('text-classification', model='hamzab/roberta-fake-news-classification')" \
    && python -c "from transformers import pipeline; pipeline('text-classification', model='Hello-SimpleAI/chatgpt-detector-roberta')"

EXPOSE 7860

# One worker: each extra worker keeps a full copy of the model in memory.
CMD ["gunicorn", "--workers", "1", "--threads", "4", "--timeout", "120", "--bind", "0.0.0.0:7860", "app:app"]
