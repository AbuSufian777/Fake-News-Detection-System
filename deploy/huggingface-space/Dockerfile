# Hugging Face Spaces (Docker, free CPU) demo image.
# The deploy script uploads the app code next to this file and pre-downloads
# the NLTK data and both models.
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
    && apt-get install -y --no-install-recommends build-essential libxml2-dev libxslt1-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt requirements-ml.txt ./
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch \
    && pip install --no-cache-dir -r requirements-ml.txt

COPY . .

# Cache the NLTK data and both models in the image so the first request is fast.
RUN python -m nltk.downloader -d /usr/local/share/nltk_data stopwords wordnet \
    && python -c "from transformers import pipeline; pipeline('text-classification', model='hamzab/roberta-fake-news-classification')" \
    && python -c "from transformers import pipeline; pipeline('text-classification', model='Hello-SimpleAI/chatgpt-detector-roberta')"

EXPOSE 7860

# One worker: each extra worker keeps a full copy of the model in memory.
CMD ["gunicorn", "--workers", "1", "--threads", "4", "--timeout", "120", "--bind", "0.0.0.0:7860", "app:app"]
