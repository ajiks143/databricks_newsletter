from __future__ import annotations

from pathlib import Path

from newsletter.config import load_sources, partition_sources
from newsletter.http import session_for
from newsletter.models import CollectionResult, NewsItem
from newsletter.parsers.feed import parse_feed_source
from newsletter.parsers.github import parse_github_org_source, parse_github_release_feed
from newsletter.parsers.html import parse_html_source
from newsletter.utils import dedupe_items


def collect_all(
    config_path: Path | str | None = None,
    *,
    include_html: bool = True,
    include_github: bool = True,
) -> CollectionResult:
    """
    Collect newsletter items: feed/atom sources first, then HTML and GitHub.

    GitHub release entries (type atom under github.*) run in the feed phase.
    """
    defaults, sources = load_sources(config_path)
    feed_sources, html_sources, github_org_sources = partition_sources(sources)

    session = session_for(defaults)
    outcome = CollectionResult()

    for source in feed_sources:
        if source.category.startswith("github."):
            result = parse_github_release_feed(
                source, defaults=defaults, session=session
            )
        else:
            result = parse_feed_source(source, defaults=defaults, session=session)
        outcome.feed_results.append(result)

    if include_github:
        for source in github_org_sources:
            result = parse_github_org_source(
                source, defaults=defaults, session=session
            )
            outcome.github_results.append(result)

    if include_html:
        for source in html_sources:
            result = parse_html_source(source, defaults=defaults, session=session)
            outcome.html_results.append(result)

    outcome.items = dedupe_items(_all_items(outcome))
    return outcome


def _all_items(outcome: CollectionResult) -> list[NewsItem]:
    items: list[NewsItem] = []
    for batch in (
        outcome.feed_results,
        outcome.github_results,
        outcome.html_results,
    ):
        for result in batch:
            items.extend(result.items)
    return items
