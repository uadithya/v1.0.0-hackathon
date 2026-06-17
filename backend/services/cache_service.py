import time
from typing import Any, Optional

_cache: dict = {}

def get(key: str) -> Optional[Any]:
    entry = _cache.get(key)
    if not entry:
        return None
    if time.time() > entry["expires_at"]:
        del _cache[key]
        return None
    return entry["value"]

def set(key: str, value: Any, ttl_seconds: int = 900):
    _cache[key] = {"value": value, "expires_at": time.time() + ttl_seconds}

def delete(key: str):
    _cache.pop(key, None)
