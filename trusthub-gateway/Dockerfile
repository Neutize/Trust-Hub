# ── Stage 1: Build ──
FROM python:3.12-slim AS builder
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends gcc && rm -rf /var/lib/apt/lists/*

COPY trusthub-sdk/ ./trusthub-sdk/
COPY start-gateway.py ./

RUN pip install --no-cache-dir ./trusthub-sdk uvicorn[standard]

# ── Stage 2: Production runner ──
FROM python:3.12-slim AS runner
WORKDIR /app

RUN groupadd --system --gid 1001 trusthub && \
    useradd --system --uid 1001 --gid trusthub gateway

COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin/uvicorn /usr/local/bin/uvicorn
COPY --from=builder /app/start-gateway.py ./

ENV PORT=8700

USER gateway
EXPOSE 8700

CMD ["uvicorn", "start-gateway:app", "--host", "0.0.0.0", "--port", "8700"]
