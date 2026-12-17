FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

WORKDIR /app

RUN apt-get update && \
    apt-get install -y --no-install-recommends libgomp1 ca-certificates && \
    rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY mcp_server ./mcp_server
COPY data/policies ./data/policies
COPY scripts ./scripts

EXPOSE 8000

CMD ["sh", "-c", "python -m app.rag.vector_store && exec python -m uvicorn app.main:app --host 0.0.0.0 --port 8000"]
