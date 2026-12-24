"""JSON file-based caching for flight search results."""

import hashlib
import json
import os
import re
import tempfile
from dataclasses import asdict
from datetime import datetime, timedelta
from pathlib import Path

from farepy.base import SearchRequest, SearchResult

DEFAULT_CACHE_DIR = Path.home() / ".local" / "share" / "farepy" / "cache"
DEFAULT_TTL_HOURS = 24

_PLAIN_NAME = re.compile(r"[A-Za-z0-9_-]+")


def _read_umask() -> int:
    mask = os.umask(0)
    os.umask(mask)
    return mask


#: The mode a plain ``open(path, "w")`` gives a new file, which cache files keep.
_FILE_MODE = 0o666 & ~_read_umask()


def _cache_dir(cache_dir: str | None = None) -> Path:
    d = Path(cache_dir) if cache_dir else DEFAULT_CACHE_DIR
    d.mkdir(parents=True, exist_ok=True)
    return d


def _plain_name(name: str, *, what: str) -> str:
    """Return ``name`` if it is letters, digits, ``_`` and ``-`` only, else raise.

    >>> _plain_name("2026-04-18_MRS_REK_0123456789ab", what="cache id")
    '2026-04-18_MRS_REK_0123456789ab'
    >>> _plain_name("a/b", what="cache id")
    Traceback (most recent call last):
    ...
    ValueError: Invalid cache id: 'a/b'. Expected letters, digits, '_' and '-' only.
    """
    if not isinstance(name, str) or not _PLAIN_NAME.fullmatch(name):
        raise ValueError(
            f"Invalid {what}: {name!r}. Expected letters, digits, '_' and '-' only."
        )
    return name


def _entry_path(folder: Path, filename: str) -> Path:
    """The path of the cache file ``filename``, which must be directly in ``folder``."""
    path = folder / filename
    if path.resolve().parent != folder.resolve():
        raise ValueError(f"Cache entry {filename!r} is not inside the cache folder")
    return path


def cache_key(request: SearchRequest, sources: list[str]) -> str:
    """Generate a deterministic cache key from search parameters."""
    key_data = {
        "origin": request.origin,
        "destination": request.destination,
        "departure_date": request.departure_date,
        "return_date": request.return_date,
        "currency": request.currency,
        "adults": request.adults,
        "non_stop": request.non_stop,
        "sources": sorted(sources),
    }
    return hashlib.sha256(json.dumps(key_data, sort_keys=True).encode()).hexdigest()[
        :12
    ]


def _cache_filename(request: SearchRequest, sources: list[str]) -> str:
    parts = [
        _plain_name(request.departure_date, what="departure date"),
        _plain_name(request.origin, what="origin"),
        _plain_name(request.destination, what="destination"),
    ]
    if request.return_date:
        parts.append(_plain_name(request.return_date, what="return date"))
    return "_".join([*parts, cache_key(request, sources)]) + ".json"


def get_cached(
    request: SearchRequest,
    sources: list[str],
    *,
    cache_dir: str | None = None,
    ttl_hours: float = DEFAULT_TTL_HOURS,
) -> dict | None:
    """Return cached result dict if fresh and complete, else None.

    An entry in which a source failed is a miss, so that the sources are asked again.
    Raises ``ValueError`` if an airport or a date of the request is not a plain name.
    """
    d = _cache_dir(cache_dir)
    path = _entry_path(d, _cache_filename(request, sources))

    if not path.exists():
        return None

    try:
        data = json.loads(path.read_text())
    except (ValueError, OSError):  # not JSON, or not text at all
        return None

    if not isinstance(data, dict):
        return None

    if data.get("sources_failed"):  # stored by a version that kept partial results
        return None

    # Check TTL
    searched_at = data.get("searched_at", "")
    if searched_at:
        try:
            ts = datetime.fromisoformat(searched_at.replace("Z", "+00:00"))
            if datetime.now(ts.tzinfo) - ts > timedelta(hours=ttl_hours):
                return None  # Expired
        except (AttributeError, TypeError, ValueError):
            pass

    data["cached"] = True
    return data


def is_mergeable(answer: dict | None) -> bool:
    """Whether a cached answer can be a part of a new result: dated, with priced offers.

    >>> dated = {"searched_at": "2026-04-18T10:00:00Z"}
    >>> is_mergeable({**dated, "offers": [{"price": 99.0}]})
    True
    >>> is_mergeable({**dated, "offers": None}) or is_mergeable({"offers": []})
    False
    """
    try:
        datetime.fromisoformat(answer["searched_at"].replace("Z", "+00:00"))
        return all(offer["price"] >= 0 for offer in answer["offers"])
    except (AttributeError, KeyError, TypeError, ValueError):
        return False


def put_cache(
    result: SearchResult,
    sources: list[str],
    *,
    cache_dir: str | None = None,
) -> str:
    """Cache a SearchResult. Returns the cache filename."""
    d = _cache_dir(cache_dir)
    fname = _cache_filename(result.request, sources)
    path = _entry_path(d, fname)

    data = asdict(result)
    # Strip raw source data from cache to save space
    for offer in data.get("offers", []):
        offer.pop("raw", None)

    _write_atomically(path, json.dumps(data, indent=2, default=str))
    return fname


def _write_atomically(path: Path, text: str) -> None:
    """Write ``text`` to ``path`` so that a reader sees the old file or the new, whole.

    The temporary file is hidden and does not end in ``.json``, so listing and
    clearing the cache never see it. The entry gets the mode a plain write would give
    it (``mkstemp`` alone would make it readable by its owner only).
    """
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(text)
        os.chmod(tmp, _FILE_MODE)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def list_cached_searches(*, cache_dir: str | None = None) -> list[dict]:
    """Return summaries of all cached results."""
    d = _cache_dir(cache_dir)
    results = []

    for path in sorted(d.glob("*.json"), reverse=True):
        try:
            data = json.loads(path.read_text())
            req = data.get("request", {})
            results.append(
                {
                    "cache_id": path.stem,
                    "filename": path.name,
                    "origin": req.get("origin", ""),
                    "destination": req.get("destination", ""),
                    "departure_date": req.get("departure_date", ""),
                    "return_date": req.get("return_date"),
                    "num_offers": len(data.get("offers", [])),
                    "sources_queried": data.get("sources_queried", []),
                    "searched_at": data.get("searched_at", ""),
                }
            )
        except (json.JSONDecodeError, OSError):
            continue

    return results


def get_cached_result(cache_id: str, *, cache_dir: str | None = None) -> dict:
    """Get a specific cached result by its ID (filename stem), whatever its age.

    Check its ``sources_failed``: earlier versions also stored partial results.

    A cache id is a plain name: letters, digits, ``_`` and ``-``. Anything else
    raises ``ValueError``.
    """
    filename = f"{_plain_name(cache_id, what='cache id')}.json"
    path = _entry_path(_cache_dir(cache_dir), filename)

    if not path.exists():
        raise FileNotFoundError(f"Cache entry not found: {cache_id}")

    data = json.loads(path.read_text())
    data["cached"] = True
    return data


def clear_cache(*, cache_dir: str | None = None) -> dict:
    """Clear all cached results. Returns count of files removed.

    A file another process removed first is skipped, not counted.
    """
    d = _cache_dir(cache_dir)
    count = 0
    for path in d.glob("*.json"):
        try:
            path.unlink()
        except FileNotFoundError:
            continue
        count += 1
    return {"cleared": count}
