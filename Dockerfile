FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src \
    WI_OWNER_ID=FGT \
    WI_DATA_DIR=/data \
    WI_BIND_HOST=127.0.0.1 \
    WI_PRIVATE_DEPLOYMENT=false \
    WI_LOCAL_TUNNEL_MODE=false \
    WI_PREPARE_RUNTIME_HOST=false \
    PORT=8765

WORKDIR /app

# PromptOps reads committed blobs from a separately mounted, read-only WI checkout.
# Git is used only for local, bounded, read-only plumbing commands.
RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
COPY src/ ./src/
COPY ui/ ./ui/
COPY config/ ./config/
RUN mkdir -p /data /app/scripts \
    && pip install --no-cache-dir --no-deps . \
    && useradd --system --uid 10001 --create-home wi \
    && chown -R wi:wi /app /data
COPY scripts/healthcheck.py ./scripts/healthcheck.py
COPY scripts/backup_wi.py ./scripts/backup_wi.py

USER wi
EXPOSE 8765

HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD ["python", "/app/scripts/healthcheck.py"]

CMD ["sh", "-c", "python -m wi.mission_control --data-dir \"$WI_DATA_DIR\" --host \"$WI_BIND_HOST\" --port \"$PORT\""]
