import json
import os
import time
from typing import Any

import config

_CACHE_DIR = config.CACHE_DIR
_TTL = config.CACHE_TTL_HOURS * 3600


def _path(key: str) -> str:
    safe = key.replace("/", "_").replace(":", "_").replace("?", "_").replace("&", "_")
    os.makedirs(_CACHE_DIR, exist_ok=True)
    return os.path.join(_CACHE_DIR, f"{safe}.json")


def get(key: str) -> Any | None:
    p = _path(key)
    if not os.path.exists(p):
        return None
    try:
        with open(p, "r") as f:
            entry = json.load(f)
        if time.time() - entry["ts"] > _TTL:
            os.remove(p)
            return None
        return entry["data"]
    except (OSError, KeyError, json.JSONDecodeError):
        return None


def set(key: str, data: Any) -> None:
    p = _path(key)
    try:
        with open(p, "w") as f:
            json.dump({"ts": time.time(), "data": data}, f)
    except OSError:
        pass


def invalidate(key: str) -> None:
    p = _path(key)
    if os.path.exists(p):
        os.remove(p)


def clear_all() -> None:
    if os.path.isdir(_CACHE_DIR):
        for f in os.listdir(_CACHE_DIR):
            if f.endswith(".json"):
                os.remove(os.path.join(_CACHE_DIR, f))
