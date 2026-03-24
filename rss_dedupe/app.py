import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import Response
from feedgen.feed import FeedGenerator

from rss_dedupe.config import Config
from rss_dedupe.fetcher import fetch_feed

logger = logging.getLogger(__name__)


def create_app(config: Config) -> FastAPI:
    cache: dict[str, bytes] = {}

    feed_map = {f.name: f for f in config.feeds}

    async def poll_feed(feed_cfg):
        while True:
            try:
                parsed = await fetch_feed(feed_cfg.url, feed_cfg.name, feed_cfg.guid_pattern)
                fg = FeedGenerator()
                fg.id(feed_cfg.url)
                fg.title(parsed.feed.get("title", feed_cfg.name))
                fg.link(href=feed_cfg.url)
                fg.description(parsed.feed.get("description", f"Deduplicated {feed_cfg.name}"))

                for e in parsed.entries:
                    fe = fg.add_entry()
                    fe.id(e.get("id", e.get("link", "")))
                    fe.title(e.get("title", ""))
                    fe.link(href=e.get("link", ""))
                    if e.get("summary"):
                        fe.summary(e["summary"])
                    if e.get("published"):
                        fe.published(e["published"])

                cache[feed_cfg.name] = fg.rss_str(pretty=True)
                logger.info("[%s] updated (%d entries)", feed_cfg.name, len(parsed.entries))
            except Exception:
                logger.exception("[%s] fetch failed", feed_cfg.name)
            await asyncio.sleep(feed_cfg.fetch_interval)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        tasks = [asyncio.create_task(poll_feed(f)) for f in config.feeds]
        yield
        for t in tasks:
            t.cancel()

    app = FastAPI(title="rss-dedupe", lifespan=lifespan)

    @app.get("/feed/{name}.xml")
    async def get_feed(name: str):
        if name not in feed_map:
            raise HTTPException(status_code=404, detail=f"Feed '{name}' not configured")
        if name not in cache:
            raise HTTPException(status_code=503, detail="Feed not yet fetched, try again shortly")
        return Response(content=cache[name], media_type="application/rss+xml; charset=utf-8")

    @app.get("/health")
    async def health():
        return {"status": "ok", "feeds": list(feed_map.keys()), "cached": list(cache.keys())}

    return app
