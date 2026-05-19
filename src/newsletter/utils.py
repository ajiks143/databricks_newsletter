from __future__ import annotations

from datetime import datetime, timedelta, timezone

from newsletter.models import NewsItem


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def within_lookback(published: datetime, lookback_days: int) -> bool:
    if published.tzinfo is None:
        published = published.replace(tzinfo=timezone.utc)
    cutoff = utc_now() - timedelta(days=lookback_days)
    return published >= cutoff


def dedupe_items(items: list[NewsItem]) -> list[NewsItem]:
    seen: set[str] = set()
    unique: list[NewsItem] = []
    for item in sorted(
        items,
        key=lambda i: i.published_at or datetime.min.replace(tzinfo=timezone.utc),
        reverse=True,
    ):
        key = item.dedupe_key()
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)
    return unique
