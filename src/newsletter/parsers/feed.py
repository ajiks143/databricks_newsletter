from __future__ import annotations

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from time import struct_time

import feedparser

from newsletter.http import fetch_text
from newsletter.models import Defaults, NewsItem, Source, SourceResult
from newsletter.utils import within_lookback


def _entry_datetime(entry: feedparser.FeedParserDict) -> datetime | None:
    parsed = entry.get("published_parsed") or entry.get("updated_parsed")
    if isinstance(parsed, struct_time):
        return datetime(*parsed[:6], tzinfo=timezone.utc)
    for key in ("published", "updated"):
        raw = entry.get(key)
        if not raw:
            continue
        try:
            return parsedate_to_datetime(raw)
        except (TypeError, ValueError):
            continue
    return None


def _entry_link(entry: feedparser.FeedParserDict) -> str | None:
    link = entry.get("link")
    if link:
        return str(link).strip()
    for link_obj in entry.get("links") or []:
        href = link_obj.get("href")
        if href:
            return str(href).strip()
    return None


def _entry_summary(entry: feedparser.FeedParserDict) -> str | None:
    for key in ("summary", "description", "content"):
        value = entry.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
        if isinstance(value, list) and value:
            first = value[0]
            if isinstance(first, dict):
                body = first.get("value")
                if isinstance(body, str) and body.strip():
                    return body.strip()
    return None


def parse_feed_source(
    source: Source,
    *,
    defaults: Defaults,
    session,
) -> SourceResult:
    result = SourceResult(source=source)
    try:
        body = fetch_text(session, source.url, timeout=defaults.request_timeout_seconds)
        snippet = body.lstrip()[:256].lower()
        if snippet.startswith("<!doctype") or snippet.startswith("<html"):
            result.error = (
                "URL returned HTML instead of a feed (login redirect or wrong URL)"
            )
            return result
        parsed = feedparser.parse(body)
        if parsed.bozo and not parsed.entries:
            exc = parsed.bozo_exception
            result.error = f"Feed parse error: {exc}"
            return result

        for entry in parsed.entries:
            url = _entry_link(entry)
            title = (entry.get("title") or "").strip()
            if not url or not title:
                continue
            published = _entry_datetime(entry)
            if published and not within_lookback(published, defaults.lookback_days):
                continue
            result.items.append(
                NewsItem(
                    source_id=source.id,
                    source_name=source.name,
                    title=title,
                    url=url,
                    published_at=published,
                    summary=_entry_summary(entry),
                    tags=source.tags,
                    category=source.category,
                    kind="feed_entry",
                )
            )
    except Exception as exc:  # noqa: BLE001 — collect per-source errors
        result.error = str(exc)
    return result
