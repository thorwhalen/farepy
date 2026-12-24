"""Search orchestration -- the main entry point for flight searches."""

import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, replace

from farepy.base import FlightOffer, SearchRequest, SearchResult
from farepy.cache import get_cached, is_mergeable, put_cache
from farepy.sources import ALL_SOURCES, make_source
from farepy.util import extract_time, now_iso, one_line, parse_leg, time_in_range

logger = logging.getLogger(__name__)


def search_flights(
    leg: str,
    departure_date: str,
    *,
    return_date: str | None = None,
    sources: list[str] | None = None,
    currency: str = "EUR",
    adults: int = 1,
    non_stop: bool | None = None,
    max_results: int = 50,
    outbound_departure_after: str | None = None,
    outbound_departure_before: str | None = None,
    outbound_arrival_after: str | None = None,
    outbound_arrival_before: str | None = None,
    inbound_departure_after: str | None = None,
    inbound_departure_before: str | None = None,
    inbound_arrival_after: str | None = None,
    inbound_arrival_before: str | None = None,
    use_cache: bool = True,
    cache_dir: str | None = None,
    cache_ttl_hours: float = 24,
) -> dict:
    """Search for flights across selected sources.

    Args:
        leg: IATA pair like "MRS-REK"
        departure_date: YYYY-MM-DD
        return_date: YYYY-MM-DD or None for one-way
        sources: List of source names (e.g. ["google_flights", "ryanair"]).
            None means all available.
        currency: ISO 4217 currency code
        adults: Number of adult travelers
        non_stop: If True, direct flights only
        max_results: Max results per source
        outbound_departure_after: HH:MM filter
        outbound_departure_before: HH:MM filter
        outbound_arrival_after: HH:MM filter
        outbound_arrival_before: HH:MM filter
        inbound_departure_after: HH:MM filter
        inbound_departure_before: HH:MM filter
        inbound_arrival_after: HH:MM filter
        inbound_arrival_before: HH:MM filter
        use_cache: Whether to use cached results. A result with failed sources is
            returned but never cached; the sources that answered are, one by one, so
            the next call asks only the others.
        cache_dir: Override default cache directory
        cache_ttl_hours: Cache time-to-live in hours

    Returns:
        SearchResult as a dict.
    """
    origin, destination = parse_leg(leg)

    request = SearchRequest(
        origin=origin,
        destination=destination,
        departure_date=departure_date,
        return_date=return_date,
        adults=adults,
        currency=currency,
        max_results=max_results,
        non_stop=non_stop,
        outbound_departure_after=outbound_departure_after,
        outbound_departure_before=outbound_departure_before,
        outbound_arrival_after=outbound_arrival_after,
        outbound_arrival_before=outbound_arrival_before,
        inbound_departure_after=inbound_departure_after,
        inbound_departure_before=inbound_departure_before,
        inbound_arrival_after=inbound_arrival_after,
        inbound_arrival_before=inbound_arrival_before,
    )

    # Determine which sources to query
    if sources is None:
        sources_to_query = [
            name for name in ALL_SOURCES if make_source(name).is_available()[0]
        ]
    else:
        sources_to_query = [s for s in sources if s in ALL_SOURCES]

    if not sources_to_query:
        return asdict(
            SearchResult(
                request=request,
                offers=[],
                sources_queried=[],
                sources_failed={
                    "all": "No sources available. Install a source package: "
                    "pip install farepy[google_flights] or pip install farepy[ryanair]"
                },
                searched_at=now_iso(),
            )
        )

    # Check cache (time filters are applied post-query, so cache key ignores them)
    if use_cache:
        cached = get_cached(
            request,
            sources_to_query,
            cache_dir=cache_dir,
            ttl_hours=cache_ttl_hours,
        )
        if cached is not None:
            # Apply time filters to cached results
            cached["offers"] = _apply_time_filters(cached.get("offers", []), request)
            return cached

    # What each source answered before, alone or in a search in which another one failed
    kept: dict[str, dict] = {}
    if use_cache:
        where = dict(cache_dir=cache_dir, ttl_hours=cache_ttl_hours)
        stored = {
            name: get_cached(request, [name], **where) for name in sources_to_query
        }
        kept = {name: answer for name, answer in stored.items() if is_mergeable(answer)}
    to_ask = [name for name in sources_to_query if name not in kept]

    # Query the others in parallel
    answered: dict[str, list[FlightOffer]] = {}
    sources_failed: dict[str, str] = {}

    def _query_source(name: str) -> tuple[str, list[FlightOffer] | str]:
        try:
            source = make_source(name)
            return name, source.search(request)
        except Exception as e:
            # The result keeps one line; the whole error goes to the log
            logger.debug("source %s failed", name, exc_info=True)
            return name, one_line(str(e))

    with ThreadPoolExecutor(max_workers=len(to_ask) or 1) as executor:
        futures = {executor.submit(_query_source, name): name for name in to_ask}
        for future in as_completed(futures):
            name, result = future.result()
            if isinstance(result, str):
                sources_failed[name] = result
            else:
                answered[name] = result

    all_offers = [asdict(offer) for offers in answered.values() for offer in offers]
    all_offers += [{"raw": None, **o} for a in kept.values() for o in a["offers"]]
    all_offers.sort(key=lambda offer: offer["price"])

    now = now_iso()
    result = SearchResult(
        request=request,
        offers=all_offers,
        sources_queried=sources_to_query,
        sources_failed=sources_failed,
        # As old as its oldest part, so that no answer outlives its time to live
        searched_at=min([now, *(answer["searched_at"] for answer in kept.values())]),
        cached=not to_ask,
    )

    # Cache the unfiltered result when it is whole: a stored partial one would stand in
    # for the full one until it expires. When it is not, or when it is as old as an answer
    # kept from before, store the new answers one by one too, each with its own age
    if use_cache and not sources_failed:
        put_cache(result, sources_to_query, cache_dir=cache_dir)
    if use_cache and (sources_failed or kept):
        for name, offers in answered.items():
            alone = replace(
                result,
                offers=offers,
                sources_queried=[name],
                sources_failed={},
                searched_at=now,
            )
            put_cache(alone, [name], cache_dir=cache_dir)

    # Apply time filters to the result
    result_dict = asdict(result)
    result_dict["offers"] = _apply_time_filters(result_dict["offers"], request)

    return result_dict


def _apply_time_filters(offers: list[dict], request: SearchRequest) -> list[dict]:
    """Filter offers by time ranges (post-query)."""
    has_outbound_filter = any(
        [
            request.outbound_departure_after,
            request.outbound_departure_before,
            request.outbound_arrival_after,
            request.outbound_arrival_before,
        ]
    )
    has_inbound_filter = any(
        [
            request.inbound_departure_after,
            request.inbound_departure_before,
            request.inbound_arrival_after,
            request.inbound_arrival_before,
        ]
    )

    if not has_outbound_filter and not has_inbound_filter:
        return offers

    filtered = []
    for offer in offers:
        outbound = offer.get("outbound", {})
        segments = outbound.get("segments", [])

        if has_outbound_filter and segments:
            dep_time = extract_time(segments[0].get("departure_time", ""))
            arr_time = extract_time(segments[-1].get("arrival_time", ""))

            if not time_in_range(
                dep_time,
                after=request.outbound_departure_after,
                before=request.outbound_departure_before,
            ):
                continue
            if not time_in_range(
                arr_time,
                after=request.outbound_arrival_after,
                before=request.outbound_arrival_before,
            ):
                continue

        inbound = offer.get("inbound")
        if has_inbound_filter and inbound:
            in_segments = inbound.get("segments", [])
            if in_segments:
                dep_time = extract_time(in_segments[0].get("departure_time", ""))
                arr_time = extract_time(in_segments[-1].get("arrival_time", ""))

                if not time_in_range(
                    dep_time,
                    after=request.inbound_departure_after,
                    before=request.inbound_departure_before,
                ):
                    continue
                if not time_in_range(
                    arr_time,
                    after=request.inbound_arrival_after,
                    before=request.inbound_arrival_before,
                ):
                    continue

        filtered.append(offer)

    return filtered
