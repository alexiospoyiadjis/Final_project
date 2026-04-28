"""Geocoding via OpenStreetMap Nominatim — free, no API key.

A small disk cache lives at ~/.curora/geocode.json so we don't re-hit the
service for the same address twice (and to stay polite with the 1 req/sec
rate limit they ask for).
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Optional
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .db import DATA_DIR


CACHE_PATH = DATA_DIR / "geocode.json"
USER_AGENT = "Curora/1.0 (class project)"
_last_request_at: float = 0.0


def _load_cache() -> dict:
    if not CACHE_PATH.exists():
        return {}
    try:
        return json.loads(CACHE_PATH.read_text())
    except Exception:
        return {}


def _save_cache(cache: dict) -> None:
    CACHE_PATH.write_text(json.dumps(cache))


def geocode(query: str) -> Optional[tuple[float, float]]:
    """Return (lat, lon) for an address-ish string, or None if not found.

    Uses an on-disk cache. Polite: 1.1s gap between live calls.
    """
    global _last_request_at
    q = (query or "").strip()
    if not q:
        return None

    cache = _load_cache()
    if q in cache:
        v = cache[q]
        return (v[0], v[1]) if v else None

    # 1.1s polite throttle
    elapsed = time.time() - _last_request_at
    if elapsed < 1.1:
        time.sleep(1.1 - elapsed)

    url = "https://nominatim.openstreetmap.org/search?" + urlencode(
        {"q": q, "format": "json", "limit": 1}
    )
    try:
        req = Request(url, headers={"User-Agent": USER_AGENT})
        with urlopen(req, timeout=6) as resp:
            results = json.loads(resp.read())
    except Exception:
        results = []
    finally:
        _last_request_at = time.time()

    if not results:
        cache[q] = None
        _save_cache(cache)
        return None

    lat = float(results[0]["lat"])
    lon = float(results[0]["lon"])
    cache[q] = [lat, lon]
    _save_cache(cache)
    return lat, lon
