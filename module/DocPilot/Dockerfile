FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONPATH=/app

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md requirements.txt utils.py ./
COPY app ./app
COPY pipelines ./pipelines
COPY demo/chat/backend ./demo/chat/backend

RUN python -m pip install --no-cache-dir -e . -r demo/chat/backend/requirements.txt \
    && mkdir -p demo/chat/backend/runs demo/chat/workspace runs \
    && useradd --create-home --uid 10001 docpilot \
    && chown -R docpilot:docpilot /app

USER docpilot

EXPOSE 8008

HEALTHCHECK --interval=10s --timeout=5s --retries=12 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8008/api/health', timeout=3)"

CMD ["python", "-m", "uvicorn", "main:app", "--app-dir", "demo/chat/backend", "--host", "0.0.0.0", "--port", "8008"]
