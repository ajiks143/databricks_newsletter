from __future__ import annotations

import os
from datetime import datetime, timezone

from newsletter.http import fetch_text
from newsletter.models import Defaults, NewsItem, Source, SourceResult
from newsletter.parsers.feed import parse_feed_source
from newsletter.utils import within_lookback


def _parse_github_datetime(raw: str) -> datetime:
    # GitHub API returns ISO 8601, e.g. 2026-05-15T12:00:00Z
    normalized = raw.replace("Z", "+00:00")
    return datetime.fromisoformat(normalized)


def parse_github_org_source(
    source: Source,
    *,
    defaults: Defaults,
    session,
) -> SourceResult:
    result = SourceResult(source=source)
    scrape = source.scrape or {}
    params = {
        "sort": scrape.get("sort", "updated"),
        "per_page": scrape.get("per_page", 30),
    }
    headers = {}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        response = session.get(
            source.url,
            params=params,
            headers=headers,
            timeout=defaults.request_timeout_seconds,
        )
        response.raise_for_status()
        repos = response.json()
        if not isinstance(repos, list):
            result.error = "Unexpected GitHub API response (expected a list)"
            return result

        for repo in repos:
            name = repo.get("full_name") or repo.get("name")
            url = repo.get("html_url")
            if not name or not url:
                continue
            updated_raw = repo.get("updated_at") or repo.get("pushed_at")
            published = None
            if updated_raw:
                published = _parse_github_datetime(updated_raw)
                if not within_lookback(published, defaults.lookback_days):
                    continue
            description = (repo.get("description") or "").strip() or None
            result.items.append(
                NewsItem(
                    source_id=source.id,
                    source_name=source.name,
                    title=name,
                    url=url,
                    published_at=published,
                    summary=description,
                    tags=source.tags,
                    category=source.category,
                    kind="github_repo",
                )
            )
    except Exception as exc:  # noqa: BLE001
        result.error = str(exc)
    return result


def parse_github_release_feed(
    source: Source,
    *,
    defaults: Defaults,
    session,
) -> SourceResult:
    """GitHub release Atom feeds use the same parser as RSS/Atom."""
    feed_result = parse_feed_source(source, defaults=defaults, session=session)
    for item in feed_result.items:
        item.kind = "github_release"
    return feed_result
