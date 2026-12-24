# farepy.cache

JSON file-based caching for flight search results.

### Functions

| [`cache_key`](#farepy.cache.cache_key)(request, sources)                        | Generate a deterministic cache key from search parameters.                        |
|-----------------------------------------------------------------------------------------------------|-----------------------------------------------------------------------------------|
| [`clear_cache`](#farepy.cache.clear_cache)(\*[, cache_dir])                       | Clear all cached results.                                                         |
| [`get_cached`](#farepy.cache.get_cached)(request, sources, \*[, cache_dir, ...]) | Return cached result dict if fresh and complete, else None.                       |
| [`get_cached_result`](#farepy.cache.get_cached_result)(cache_id, \*[, cache_dir])       | Get a specific cached result by its ID (filename stem), whatever its age.         |
| [`is_mergeable`](#farepy.cache.is_mergeable)(answer)                               | Whether a cached answer can be a part of a new result: dated, with priced offers. |
| [`list_cached_searches`](#farepy.cache.list_cached_searches)(\*[, cache_dir])              | Return summaries of all cached results.                                           |
| [`put_cache`](#farepy.cache.put_cache)(result, sources, \*[, cache_dir])        | Cache a SearchResult.                                                             |

### farepy.cache.cache_key(request, sources)

Generate a deterministic cache key from search parameters.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)

### farepy.cache.clear_cache(`*`, cache_dir=None)

Clear all cached results. Returns count of files removed.

A file another process removed first is skipped, not counted.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### farepy.cache.get_cached(request, sources, `*`, cache_dir=None, ttl_hours=24)

Return cached result dict if fresh and complete, else None.

An entry in which a source failed is a miss, so that the sources are asked again.
Raises `ValueError` if an airport or a date of the request is not a plain name.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict) | [`None`](https://docs.python.org/3/builtins/constants.html#None)

### farepy.cache.get_cached_result(cache_id, `*`, cache_dir=None)

Get a specific cached result by its ID (filename stem), whatever its age.

Check its `sources_failed`: earlier versions also stored partial results.

A cache id is a plain name: letters, digits, `_` and `-`. Anything else
raises `ValueError`.

* **Return type:**
  [`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)

### farepy.cache.is_mergeable(answer)

Whether a cached answer can be a part of a new result: dated, with priced offers.

```pycon
>>> dated = {"searched_at": "2026-04-18T10:00:00Z"}
>>> is_mergeable({**dated, "offers": [{"price": 99.0}]})
True
>>> is_mergeable({**dated, "offers": None}) or is_mergeable({"offers": []})
False
```

* **Return type:**
  [`bool`](https://docs.python.org/3/builtins/functions.html#bool)

### farepy.cache.list_cached_searches(`*`, cache_dir=None)

Return summaries of all cached results.

* **Return type:**
  [`list`](https://docs.python.org/3/builtins/stdtypes.html#list)[[`dict`](https://docs.python.org/3/builtins/stdtypes.html#dict)]

### farepy.cache.put_cache(result, sources, `*`, cache_dir=None)

Cache a SearchResult. Returns the cache filename.

* **Return type:**
  [`str`](https://docs.python.org/3/builtins/stdtypes.html#str)
