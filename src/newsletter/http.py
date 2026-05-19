from __future__ import annotations

import requests

from newsletter.models import Defaults


def session_for(defaults: Defaults) -> requests.Session:
    session = requests.Session()
    session.headers.update({"User-Agent": defaults.user_agent})
    return session


def fetch_text(session: requests.Session, url: str, *, timeout: int) -> str:
    response = session.get(url, timeout=timeout)
    response.raise_for_status()
    return response.text
