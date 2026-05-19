from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class SourceType(str, Enum):
    RSS = "rss"
    ATOM = "atom"
    HTML_INDEX = "html_index"
    GITHUB_ORG = "github_org"


FEED_SOURCE_TYPES = frozenset({SourceType.RSS.value, SourceType.ATOM.value})
HTML_SOURCE_TYPES = frozenset({SourceType.HTML_INDEX.value})
GITHUB_SOURCE_TYPES = frozenset({SourceType.GITHUB_ORG.value})


@dataclass(frozen=True)
class Defaults:
    enabled: bool
    lookback_days: int
    request_timeout_seconds: int
    user_agent: str


@dataclass(frozen=True)
class Source:
    id: str
    name: str
    type: str
    url: str
    category: str
    tags: tuple[str, ...] = ()
    enabled: bool = True
    priority: str | None = None
    repo: str | None = None
    scrape: dict | None = None
    notes: str | None = None

    @property
    def is_feed(self) -> bool:
        return self.type in FEED_SOURCE_TYPES

    @property
    def is_html(self) -> bool:
        return self.type in HTML_SOURCE_TYPES

    @property
    def is_github_org(self) -> bool:
        return self.type in GITHUB_SOURCE_TYPES


@dataclass
class NewsItem:
    source_id: str
    source_name: str
    title: str
    url: str
    published_at: datetime | None = None
    summary: str | None = None
    tags: tuple[str, ...] = ()
    category: str = ""
    kind: str = "entry"  # feed_entry | html_link | github_release | github_repo

    def dedupe_key(self) -> str:
        return self.url.rstrip("/").lower()


@dataclass
class SourceResult:
    source: Source
    items: list[NewsItem] = field(default_factory=list)
    error: str | None = None


@dataclass
class CollectionResult:
    feed_results: list[SourceResult] = field(default_factory=list)
    html_results: list[SourceResult] = field(default_factory=list)
    github_results: list[SourceResult] = field(default_factory=list)
    items: list[NewsItem] = field(default_factory=list)

    @property
    def errors(self) -> list[tuple[str, str]]:
        out: list[tuple[str, str]] = []
        for batch in (self.feed_results, self.html_results, self.github_results):
            for result in batch:
                if result.error:
                    out.append((result.source.id, result.error))
        return out
