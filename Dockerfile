# Phase 1: Base image optimized for python
FROM python:3.10-slim-bookworm

# Phase 2: Set environmental variables to optimize python execution inside container
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HUB_DISABLE_SYMLINKS_WARNING=1 \
    PYTHONPATH=/app

WORKDIR /app

# Phase 3: Install minimal native compiler tools (for building any dependencies if needed)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Phase 4: Copy and install Python requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Phase 5: Download and freeze the neural models inside the image layers
# (This caches all model weights, making the server start up instantly)
COPY scripts/download_models.py ./scripts/download_models.py
RUN python scripts/download_models.py

# Phase 6: Copy source code, configurations, and physical SQLite clinical database
COPY app/ ./app/
COPY data/hpo_annotations.db ./data/hpo_annotations.db
COPY .env .

# Phase 7: Expose local API port 8000
EXPOSE 8000

# Phase 8: Start high-performance production FastAPI server using Uvicorn
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
