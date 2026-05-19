from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from newsletter.models import Defaults, Source

# Top-level YAML keys whose values are source lists.
_SOURCE_LIST_KEYS = (
    "blogs",
    "release_notes",
    "feature_release_notes",
    "community",
    "events_and_media",
    "status_and_apis",
)

# Nested under `github:` — each value is a list of sources.
_GITHUB_LIST_KEYS = ("org_api", "releases", "related_orgs")


def _project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def default_config_path() -> Path:
    return _project_root() / "config" / "sources.yaml"


def load_config(path: Path | str | None = None) -> dict[str, Any]:
    config_path = Path(path) if path else default_config_path()
    with config_path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def load_defaults(config: dict[str, Any]) -> Defaults:
    raw = config.get("defaults") or {}
    return Defaults(
        enabled=bool(raw.get("enabled", True)),
        lookback_days=int(raw.get("lookback_days", 14)),
        request_timeout_seconds=int(raw.get("request_timeout_seconds", 30)),
        user_agent=str(
            raw.get(
                "user_agent",
                "DatabricksNewsletterBot/1.0",
            )
        ),
    )


def _source_from_dict(
    raw: dict[str, Any],
    *,
    category: str,
    defaults: Defaults,
) -> Source:
    enabled = raw.get("enabled", defaults.enabled)
    tags = raw.get("tags") or []
    return Source(
        id=str(raw["id"]),
        name=str(raw["name"]),
        type=str(raw["type"]),
        url=str(raw["url"]),
        category=category,
        tags=tuple(str(t) for t in tags),
        enabled=bool(enabled),
        priority=raw.get("priority"),
        repo=raw.get("repo"),
        scrape=raw.get("scrape"),
        notes=raw.get("notes"),
    )


def _iter_github_sources(
    github_section: dict[str, Any],
    defaults: Defaults,
) -> list[Source]:
    sources: list[Source] = []
    for key in _GITHUB_LIST_KEYS:
        for raw in github_section.get(key) or []:
            category = f"github.{key}"
            sources.append(_source_from_dict(raw, category=category, defaults=defaults))
    return sources


def load_sources(path: Path | str | None = None) -> tuple[Defaults, list[Source]]:
    config = load_config(path)
    defaults = load_defaults(config)
    sources: list[Source] = []

    for key in _SOURCE_LIST_KEYS:
        for raw in config.get(key) or []:
            sources.append(_source_from_dict(raw, category=key, defaults=defaults))

    github_section = config.get("github")
    if isinstance(github_section, dict):
        sources.extend(_iter_github_sources(github_section, defaults))

    return defaults, sources


def partition_sources(sources: list[Source]) -> tuple[list[Source], list[Source], list[Source]]:
    """Return (feed, html, github_org) sources in processing order."""
    enabled = [s for s in sources if s.enabled]
    feeds = [s for s in enabled if s.is_feed]
    html = [s for s in enabled if s.is_html]
    github = [s for s in enabled if s.is_github_org]
    return feeds, html, github
