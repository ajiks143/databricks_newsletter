from __future__ import annotations

from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from newsletter.http import fetch_text
from newsletter.models import Defaults, NewsItem, Source, SourceResult

_SKIP_PATH_SUFFIXES = (
    "#",
    "/login",
    "/signup",
    "/legal/",
    "/privacy",
    "/terms",
)
_MIN_TITLE_LEN = 8
_MAX_TITLE_LEN = 300
_MAX_LINKS_PER_SOURCE = 50


def _same_site(base: str, candidate: str) -> bool:
    base_host = urlparse(base).netloc.lower()
    candidate_host = urlparse(candidate).netloc.lower()
    if not candidate_host:
        return True
    if base_host == candidate_host:
        return True
    # docs.databricks.com vs databricks.com subdomains
    return base_host.endswith(candidate_host) or candidate_host.endswith(base_host)


def _looks_like_content_link(href: str, title: str) -> bool:
    lower_href = href.lower()
    if any(lower_href.endswith(suffix) for suffix in _SKIP_PATH_SUFFIXES if suffix != "#"):
        return False
    if lower_href.startswith(("mailto:", "javascript:", "tel:")):
        return False
    if len(title) < _MIN_TITLE_LEN or len(title) > _MAX_TITLE_LEN:
        return False
    if title.lower() in {"read more", "learn more", "see more", "home", "sign in"}:
        return False
    return True


def parse_html_source(
    source: Source,
    *,
    defaults: Defaults,
    session,
) -> SourceResult:
    result = SourceResult(source=source)
    try:
        html = fetch_text(session, source.url, timeout=defaults.request_timeout_seconds)
        soup = BeautifulSoup(html, "html.parser")
        seen_urls: set[str] = set()

        for anchor in soup.find_all("a", href=True):
            href = anchor["href"].strip()
            if not href or href.startswith("#"):
                continue
            absolute = urljoin(source.url, href)
            if not _same_site(source.url, absolute):
                continue
            title = " ".join(anchor.get_text(" ", strip=True).split())
            if not _looks_like_content_link(absolute, title):
                continue
            key = absolute.rstrip("/").lower()
            if key in seen_urls:
                continue
            seen_urls.add(key)
            result.items.append(
                NewsItem(
                    source_id=source.id,
                    source_name=source.name,
                    title=title,
                    url=absolute,
                    published_at=None,
                    summary=None,
                    tags=source.tags,
                    category=source.category,
                    kind="html_link",
                )
            )
            if len(result.items) >= _MAX_LINKS_PER_SOURCE:
                break
    except Exception as exc:  # noqa: BLE001
        result.error = str(exc)
    return result
