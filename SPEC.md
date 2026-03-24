# rss-dedupe: RSS Feed Proxy with Stable GUIDs

## Problem

Some RSS publishers (notably ka-news.de) rotate date components in their article URLs daily. For example:

```
Day 1: https://www.ka-news.de/.../23-3-26-106676515
Day 2: https://www.ka-news.de/.../24-3-26-106676515
```

Since RSS readers use the `<guid>` (or `<link>`) to identify entries, this produces duplicates every time the URL changes — even though the article content is identical. The stable identifier (`106676515`) is buried in the URL.

## Solution

A lightweight feed proxy that:

1. Periodically fetches upstream RSS feeds
2. Extracts a stable article ID from each entry's URL using a configurable regex
3. Rewrites the `<guid>` to use the stable ID
4. Serves a clean, deduplicated feed over HTTP

## Architecture

```
[ka-news RSS] --fetch--> [rss-dedupe proxy] --serve--> [RSS reader]
                              |
                         [SQLite cache]
```

Single Python process. No external dependencies beyond the feeds themselves.

## Configuration

```yaml
feeds:
  - name: ksc                          # used in serve path: /feed/ksc.xml
    url: https://www.ka-news.de/...    # upstream feed URL
    guid_pattern: "-(\\d{9,})$"        # regex applied to <link>/<guid> to extract stable ID
    fetch_interval: 1800               # seconds (default: 1800 = 30 min)

server:
  host: 0.0.0.0
  port: 8090
```

### `guid_pattern`

A regex with one capture group, applied to the entry's URL. The first capture group becomes the new GUID. If the pattern doesn't match, the original GUID is kept unchanged.

Examples:
| URL | Pattern | Extracted GUID |
|-----|---------|---------------|
| `.../23-3-26-106676515` | `-(\d{9,})$` | `106676515` |
| `.../24-3-26-106676515` | `-(\d{9,})$` | `106676515` |

## Feed Processing Pipeline

For each configured feed, on every fetch cycle:

1. **Fetch** the upstream feed via HTTP (follow redirects, 30s timeout)
2. **Parse** the RSS/Atom XML
3. **For each entry:**
   a. Apply `guid_pattern` to the entry's `<link>` (or `<guid>` if link is absent)
   b. If match: replace `<guid>` with the captured stable ID
   c. If no match: keep original GUID unchanged
   d. Store entry in SQLite keyed by the new stable GUID
   e. On conflict (same GUID exists): update the URL/link to the latest version, keep first-seen publish date
4. **Serve** the deduplicated entries as a valid RSS 2.0 feed

## Storage (SQLite)

Single table, one row per unique article:

```sql
CREATE TABLE entries (
    guid       TEXT PRIMARY KEY,   -- stable extracted ID
    feed_name  TEXT NOT NULL,      -- e.g. "ksc"
    title      TEXT,
    link       TEXT,               -- latest URL (updated on re-fetch)
    summary    TEXT,
    published  TEXT,               -- first-seen publish date (ISO 8601)
    fetched_at TEXT                -- last time this entry was seen upstream
);
```

Entries older than 90 days can be pruned on startup.

## HTTP Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/feed/{name}.xml` | Deduplicated RSS 2.0 feed (last 100 entries) |
| GET | `/health` | `{"status": "ok"}` |

### Feed response

- Content-Type: `application/rss+xml; charset=utf-8`
- The `<channel>` metadata (title, description, link) is forwarded from the upstream feed
- Entries are ordered by `published` descending

## Deployment

Intended to run on Proxmox (LXC or as a systemd service). Minimal resource usage:

- Single Python process
- SQLite file on local disk
- No authentication required (LAN only)

## Non-Goals

- No web UI
- No feed discovery or OPML import
- No content transformation beyond GUID rewriting
- No multi-user support
