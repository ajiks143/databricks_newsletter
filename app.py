#!/usr/bin/env python3
"""Entry point for Databricks Apps and local `python app.py`."""

from __future__ import annotations

import os
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(_ROOT / "src"))

from newsletter.serve import run_server  # noqa: E402

if __name__ == "__main__":
    host = os.environ.get("DATABRICKS_APP_HOST", "0.0.0.0")
    port = int(os.environ.get("DATABRICKS_APP_PORT", "8000"))
    data_file = os.environ.get("NEWSLETTER_DATA_FILE", "output.json")
    run_server(host=host, port=port, data_path=_ROOT / data_file)
