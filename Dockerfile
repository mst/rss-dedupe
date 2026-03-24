FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

WORKDIR /app

COPY requirements.txt .
RUN uv pip install --system --no-cache -r requirements.txt

COPY rss_dedupe/ rss_dedupe/

EXPOSE 8090

CMD ["python", "-m", "rss_dedupe"]
