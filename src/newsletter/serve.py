"""Serve the newsletter UI and output.json locally or on Databricks Apps."""

from __future__ import annotations

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def _project_root() -> Path:
    return Path(__file__).resolve().parents[2]


class NewsletterHandler(SimpleHTTPRequestHandler):
    """Serve project root so /web/* and /output.json are both available."""

    def __init__(self, *args, directory: str | None = None, **kwargs):
        super().__init__(*args, directory=directory, **kwargs)

    def do_GET(self) -> None:
        if self.path in ("", "/"):
            self.path = "/web/index.html"
        return super().do_GET()

    def log_message(self, format: str, *args) -> None:  # noqa: A003
        if args and str(args[0]).startswith("2"):
            return
        super().log_message(format, *args)


def run_server(
    *,
    host: str = "0.0.0.0",
    port: int = 8000,
    data_path: Path | None = None,
    root: Path | None = None,
) -> None:
    """Start the HTTP server (blocks until interrupted)."""
    project_root = root or _project_root()
    data_file = data_path or (project_root / "output.json")

    if not data_file.is_file():
        print(f"Warning: data file not found: {data_file}")
    if not (project_root / "web" / "index.html").is_file():
        raise SystemExit(f"UI not found at {project_root / 'web' / 'index.html'}")

    handler = partial(NewsletterHandler, directory=str(project_root))
    server = ThreadingHTTPServer((host, port), handler)
    print(f"Serving newsletter UI at http://{host}:{port}/")
    print(f"Data file: {data_file}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Serve the Databricks newsletter UI.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument(
        "--data",
        type=Path,
        default=_project_root() / "output.json",
        help="Path to collection JSON (served as /output.json from project root)",
    )
    args = parser.parse_args(argv)
    run_server(host=args.host, port=args.port, data_path=args.data)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
