FROM ghcr.io/astral-sh/uv:0.13.9 AS uv
FROM python:3.12-slim
COPY --from=uv /uv /usr/local/bin/uv
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg ca-certificates && rm -rf /var/lib/apt/lists/*
WORKDIR /srv/app
COPY uv.lock pyproject.toml ./
RUN uv sync --locked --no-dev --no-install-project && useradd --create-home desk
COPY app ./app
COPY eval ./eval
RUN mkdir -p .cache/tts && chown -R desk:desk .cache
USER desk
ENV PATH="/srv/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1
CMD ["sh","-c","exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1 --no-proxy-headers --no-access-log"]
