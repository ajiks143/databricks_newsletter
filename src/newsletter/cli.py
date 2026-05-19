from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from newsletter.collector import collect_all
from newsletter.config import default_config_path, load_sources, partition_sources


def _serialize_item(item) -> dict:
    data = asdict(item)
    published = data.get("published_at")
    if isinstance(published, datetime):
        data["published_at"] = published.isoformat()
    return data


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Collect Databricks updates (feeds first, then HTML scrapers).",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=default_config_path(),
        help="Path to sources.yaml",
    )
    parser.add_argument(
        "--list-sources",
        action="store_true",
        help="Print enabled sources grouped by processing phase and exit",
    )
    parser.add_argument(
        "--skip-html",
        action="store_true",
        help="Only run RSS/Atom and GitHub feeds (no HTML index scrapers)",
    )
    parser.add_argument(
        "--skip-github-org",
        action="store_true",
        help="Skip GitHub organization API source",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print collected items as JSON",
    )
    args = parser.parse_args(argv)

    if args.list_sources:
        _print_sources(args.config)
        return 0

    result = collect_all(
        args.config,
        include_html=not args.skip_html,
        include_github=not args.skip_github_org,
    )

    if args.json:
        payload = {
            "item_count": len(result.items),
            "errors": [{"source_id": sid, "message": msg} for sid, msg in result.errors],
            "items": [_serialize_item(item) for item in result.items],
        }
        json.dump(payload, sys.stdout, indent=2)
        print()
    else:
        _print_summary(result)

    return 1 if result.errors else 0


def _print_sources(config_path: Path) -> None:
    _, sources = load_sources(config_path)
    feeds, html, github = partition_sources(sources)
    phases = [
        ("Feeds (RSS/Atom + GitHub releases)", feeds),
        ("GitHub org API", github),
        ("HTML index scrapers", html),
    ]
    for title, group in phases:
        print(f"\n{title} ({len(group)})")
        for source in group:
            print(f"  - {source.id} [{source.type}] {source.url}")


def _print_summary(result) -> None:
    print(f"Collected {len(result.items)} unique items")
    feed_count = sum(len(r.items) for r in result.feed_results)
    html_count = sum(len(r.items) for r in result.html_results)
    gh_count = sum(len(r.items) for r in result.github_results)
    print(f"  Feeds: {feed_count} raw | HTML: {html_count} raw | GitHub org: {gh_count} raw")

    if result.errors:
        print(f"\n{len(result.errors)} source(s) failed:")
        for source_id, message in result.errors:
            print(f"  - {source_id}: {message}")

    print("\nLatest items:")
    for item in result.items[:15]:
        date = (
            item.published_at.strftime("%Y-%m-%d")
            if item.published_at
            else "no date"
        )
        print(f"  [{date}] {item.title}")
        print(f"           {item.url}")


if __name__ == "__main__":
    raise SystemExit(main())
