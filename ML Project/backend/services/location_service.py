"""Photon OpenStreetMap address suggestions plus coordinate validation."""
import json
import os
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from backend.services.provider_errors import ProviderUnavailable

_cache = {}
_cache_ttl = 10 * 60
_lock = threading.Lock()
_last_request = 0.0


def search(query):
    global _last_request
    if not isinstance(query, str):
        raise ValueError("Enter an area name to search.")
    term = query.strip()
    if len(term) < 2 or len(term) > 120:
        raise ValueError("Enter an area name between 2 and 120 characters.")
    key = term.casefold()
    now = time.time()
    cached = _cache.get(key)
    if cached and now - cached[0] < _cache_ttl:
        return cached[1]

    with _lock:
        wait = 1.0 - (time.monotonic() - _last_request)
        if wait > 0:
            time.sleep(wait)
        params = urlencode({"q": term, "limit": 7, "lang": "en"})
        base_url = os.environ.get("ORBITAL_GEOCODER_URL", "https://photon.komoot.io").rstrip("/")
        request = Request(f"{base_url}/api/?{params}", headers={"User-Agent": os.environ.get("ORBITAL_GEOCODER_USER_AGENT", "ORBITAL-Student-Project/1.0")})
        _last_request = time.monotonic()
        try:
            with urlopen(request, timeout=8) as response:
                data = json.loads(response.read().decode("utf-8"))
        except (HTTPError, URLError, TimeoutError, OSError, ValueError) as error:
            raise ProviderUnavailable("Area search is temporarily unavailable. You can still select a point directly on the map.") from error

    results = []
    for feature in data.get("features", []) if isinstance(data, dict) else []:
        item = feature.get("geometry", {}).get("coordinates", [])
        properties = feature.get("properties") or {}
        try:
            lon, lat = float(item[0]), float(item[1])
        except (IndexError, KeyError, TypeError, ValueError):
            continue
        label = ", ".join(part for part in (" ".join(filter(None, (properties.get("housenumber"), properties.get("street")))) or properties.get("name"), properties.get("district"), properties.get("city"), properties.get("state"), properties.get("country")) if part)
        results.append({"name": label[:240],
                        "latitude": round(lat, 6), "longitude": round(lon, 6),
                        "source": "Photon / OpenStreetMap"})
    _cache[key] = (time.time(), results)
    return results


def coordinate_location(latitude, longitude, label=None):
    if isinstance(latitude, bool) or isinstance(longitude, bool):
        raise ValueError("Coordinates must be numeric.")
    try:
        lat, lon = float(latitude), float(longitude)
    except (TypeError, ValueError):
        raise ValueError("Coordinates must be numeric.") from None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Latitude must be -90 to 90 and longitude -180 to 180.")
    if label is not None and (not isinstance(label, str) or len(label) > 240):
        raise ValueError("Location name must be text under 240 characters.")
    return {"name": label or "Selected coordinates", "latitude": round(lat, 5), "longitude": round(lon, 5),
            "source": "USER COORDINATES"}
