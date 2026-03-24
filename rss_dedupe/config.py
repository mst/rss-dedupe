from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class FeedConfig:
    name: str
    url: str
    guid_pattern: str | None = None
    fetch_interval: int = 1800


@dataclass
class ServerConfig:
    host: str = "0.0.0.0"
    port: int = 8090


@dataclass
class Config:
    feeds: list[FeedConfig] = field(default_factory=list)
    server: ServerConfig = field(default_factory=ServerConfig)


def load_config(path: str) -> Config:
    with open(path) as f:
        raw = yaml.safe_load(f) or {}

    feeds = [
        FeedConfig(
            name=f["name"],
            url=f["url"],
            guid_pattern=f.get("guid_pattern"),
            fetch_interval=f.get("fetch_interval", 1800),
        )
        for f in raw.get("feeds", [])
    ]
    server_raw = raw.get("server", {})
    return Config(feeds=feeds, server=ServerConfig(**server_raw))
