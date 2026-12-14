# ── Stage 1: Build ──
FROM python:3.12-slim AS builder
WORKDIR /app

# Exact, checksummed versions, so a hijacked new release of a package cannot get in by itself.
# To update, see the first lines of requirements.lock
COPY trusthub-gateway/requirements.lock ./
RUN pip install --no-cache-dir --require-hashes --only-binary :all: -r requirements.lock

COPY start-gateway.py ./
COPY trusthub-sdk/ ./trusthub-sdk/
RUN pip install --no-cache-dir --no-deps --no-build-isolation --no-index ./trusthub-sdk

# ── Stage 2: Production runner ──
FROM python:3.12-slim AS runner
WORKDIR /app

RUN groupadd --system --gid 1001 trusthub && \
    useradd --system --uid 1001 --gid trusthub --create-home gateway && \
    mkdir -p /home/gateway/.trusthub && \
    chown -R gateway:trusthub /home/gateway /app

COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY --from=builder /usr/local/bin/uvicorn /usr/local/bin/uvicorn
COPY --from=builder /app/start-gateway.py ./

ENV PORT=8080

USER gateway
EXPOSE 8080

CMD ["uvicorn", "start-gateway:app", "--host", "0.0.0.0", "--port", "8080"]
