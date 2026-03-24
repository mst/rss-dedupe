# rss-dedupe

A service that deduplicates RSS feed entries, exposing a clean deduplicated feed.

## Features

- Fetches and aggregates multiple RSS feeds
- Deduplicates entries by URL, title similarity, and content hash
- Serves a deduplicated RSS/Atom feed via HTTP
- Persistent storage with SQLite
- Configurable via YAML

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

```bash
# Configure feeds in config.yaml, then:
python -m rss_dedupe
```

The deduplicated feed is served at `http://localhost:8000/feed`.

## Configuration

Edit `config.yaml` to add your source feeds:

```yaml
feeds:
  - url: https://example.com/feed.xml
  - url: https://other.example.com/rss

server:
  host: 0.0.0.0
  port: 8000

dedupe:
  check_interval: 300  # seconds between feed checks
```
