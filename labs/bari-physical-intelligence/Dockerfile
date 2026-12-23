FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

RUN groupadd --system --gid 10001 bari     && useradd --system --uid 10001 --gid bari --home-dir /nonexistent --shell /usr/sbin/nologin bari

COPY pyproject.toml ./
COPY src ./src

RUN python -m pip install --no-cache-dir ".[api,postgres]"

USER 10001:10001

ENV BARI_PI_HOST=0.0.0.0
ENV BARI_PI_PORT=8000

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --start-period=15s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)" || exit 1

CMD ["bari-pi-api"]
