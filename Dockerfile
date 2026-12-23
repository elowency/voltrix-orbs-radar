FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    RADAR_STATE_PATH=/app/data/state.json \
    RADAR_POLL_INTERVAL_SECONDS=900

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY radar ./radar
RUN mkdir -p /app/data && useradd --system --uid 10001 radar \
    && chown -R radar:radar /app
USER radar

VOLUME ["/app/data"]
CMD ["python", "-m", "radar.worker"]
