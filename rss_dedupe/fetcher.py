import re
from datetime import datetime, timezone
from time import mktime

import feedparser
import httpx


def extract_stable_guid(url: str, pattern: str) -> str | None:
    m = re.search(pattern, url)
    return m.group(1) if m else None


async def fetch_feed(url: str, name: str, guid_pattern: str | None) -> feedparser.FeedParserDict:
    async with httpx.AsyncClient() as client:
        resp = await client.get(url, follow_redirects=True, timeout=30)
        resp.raise_for_status()

    parsed = feedparser.parse(resp.text)

    if guid_pattern:
        for entry in parsed.entries:
            link = entry.get("link", "")
            stable = extract_stable_guid(link, guid_pattern)
            if stable:
                entry["id"] = f"{name}:{stable}"

    return parsed
