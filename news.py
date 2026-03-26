"""Fetch latest business / market headlines (NewsAPI or RSS fallback)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse

import feedparser
import requests

NEWSAPI_URL = "https://newsapi.org/v2/top-headlines"
# Free RSS sources when NEWS_API_KEY is not set
DEFAULT_RSS_FEEDS = (
    "https://feeds.bbci.co.uk/news/business/rss.xml",
    "https://finance.yahoo.com/news/rssindex",
)


@dataclass(frozen=True)
class Headline:
    title: str
    source: str | None
    url: str | None


def _newsapi_headlines(api_key: str, limit: int = 15) -> list[Headline]:
    params: dict[str, Any] = {
        "apiKey": api_key,
        "category": "business",
        "language": "en",
        "pageSize": limit,
    }
    r = requests.get(NEWSAPI_URL, params=params, timeout=20)
    r.raise_for_status()
    data = r.json()
    if data.get("status") != "ok":
        raise RuntimeError(data.get("message", "NewsAPI error"))
    out: list[Headline] = []
    for a in data.get("articles") or []:
        title = (a.get("title") or "").strip()
        if not title:
            continue
        src = a.get("source") or {}
        name = src.get("name") if isinstance(src, dict) else None
        out.append(Headline(title=title, source=name, url=a.get("url")))
    return out[:limit]


def _rss_headlines(feed_urls: tuple[str, ...], per_feed: int = 8) -> list[Headline]:
    out: list[Headline] = []
    seen: set[str] = set()
    for url in feed_urls:
        try:
            parsed = feedparser.parse(url)
        except Exception:  # noqa: BLE001
            continue
        host = urlparse(url).netloc or url
        for entry in (parsed.entries or [])[:per_feed]:
            title = (getattr(entry, "title", None) or "").strip()
            if not title or title in seen:
                continue
            seen.add(title)
            link = getattr(entry, "link", None)
            out.append(Headline(title=title, source=host, url=link))
    return out


def get_business_headlines(limit: int = 15) -> list[Headline]:
    """
    Prefer NewsAPI when NEWS_API_KEY is set; otherwise aggregate a few public RSS feeds.
    """
    key = (os.environ.get("NEWS_API_KEY") or "").strip()
    if key:
        return _newsapi_headlines(key, limit=limit)
    return _rss_headlines(DEFAULT_RSS_FEEDS, per_feed=max(5, limit // 2))[:limit]


def format_headlines(headlines: list[Headline]) -> str:
    lines = ["## News headlines (unstructured)", ""]
    for i, h in enumerate(headlines, start=1):
        src = f" — {h.source}" if h.source else ""
        lines.append(f"{i}. {h.title}{src}")
    if len(headlines) == 0:
        lines.append("(No headlines retrieved.)")
    return "\n".join(lines)
