"""Google Flights source via the fast-flights library.

Uses reverse-engineered Protobuf encoding to query Google Flights directly
via HTTP -- no browser automation needed. Covers virtually all European LCCs
including Ryanair, easyJet, Wizz Air, Vueling, Transavia, and more.

Install: pip install "farepy[google_flights]" (bounds fast-flights and primp to
versions this source works with).
"""

import re
from datetime import datetime, timedelta
from importlib.metadata import PackageNotFoundError, version

from farepy.base import FlightOffer, Itinerary, SearchRequest, Segment

_INSTALL_HINT = 'pip install "farepy[google_flights]"'
# primp from this major on lacks the browser profile fast-flights 2.x impersonates.
# Keep in step with the `google_flights` extra in pyproject.toml.
_PRIMP_BELOW_MAJOR = 1
# Text of Google's cookie consent page, as fast-flights quotes it when it finds no
# flights on it (lower case): the page's title, and the host its links point to.
_CONSENT_PAGE_MARKERS = ("before you continue to google", "consent.google.com")
CONSENT_MESSAGE = (
    "Google asks for cookie consent from this address, so it returned no flights"
)


class GoogleConsentPage(RuntimeError):
    """Google answered a search with its cookie consent page instead of results.

    Not an empty result: the search was not run. Answering the page is left to
    whoever runs the search.
    """


class GoogleFlightsSource:
    name = "google_flights"

    def __init__(self, **_kwargs):
        pass

    def is_available(self) -> tuple[bool, str]:
        """Say whether the installed fast-flights and primp can run :meth:`search`.

        Checks the names ``search`` imports (fast-flights 3 removed them) and that
        primp is below the version the ``google_flights`` extra allows.
        """
        try:
            import fast_flights  # noqa: F401
        except ImportError:
            return False, f"fast-flights not installed. Run: {_INSTALL_HINT}"
        try:
            _search_api()
        except Exception as e:  # ImportError, or whatever a lazy module raises
            found = _installed_version("fast-flights") or "(unknown version)"
            return False, (
                f"fast-flights {found} lacks the API this source uses ({e}); "
                f"it needs fast-flights 2.x. Run: {_INSTALL_HINT}"
            )
        primp = _installed_version("primp")
        if _major(primp) >= _PRIMP_BELOW_MAJOR:
            return False, (
                f"primp {primp} cannot impersonate the browser fast-flights 2.x "
                f"asks for; this source needs primp<{_PRIMP_BELOW_MAJOR}. "
                f"Run: {_INSTALL_HINT}"
            )
        return True, "Google Flights source ready (via fast-flights)."

    def search(self, request: SearchRequest) -> list[FlightOffer]:
        FlightData, Passengers, create_filter, get_flights_from_filter = _search_api()

        flight_data = [
            FlightData(
                date=request.departure_date,
                from_airport=request.origin,
                to_airport=request.destination,
            )
        ]

        trip = "one-way"
        if request.return_date:
            trip = "round-trip"
            flight_data.append(
                FlightData(
                    date=request.return_date,
                    from_airport=request.destination,
                    to_airport=request.origin,
                )
            )

        max_stops = 0 if request.non_stop else None

        filt = create_filter(
            flight_data=flight_data,
            trip=trip,
            passengers=Passengers(adults=request.adults),
            seat="economy",
            max_stops=max_stops,
        )

        try:
            result = get_flights_from_filter(
                filter=filt,
                currency=request.currency or "",
            )
        except RuntimeError as e:
            if _is_consent_page(str(e)):
                raise GoogleConsentPage(CONSENT_MESSAGE) from e
            raise

        offers = []
        for flight in result.flights:
            offer = _convert_flight(flight, request)
            if offer is not None:
                offers.append(offer)

        return offers


def _is_consent_page(text: str) -> bool:
    """Whether ``text`` (an error quoting the page fast-flights got) is the consent page.

    >>> _is_consent_page("No flights found:\\nEN * Deutsch\\n# Before you continue to Google")
    True
    >>> _is_consent_page("No flights found:\\nMarseille to Reykjavik\\nNo results")
    False
    """
    lowered = text.lower()
    return any(marker in lowered for marker in _CONSENT_PAGE_MARKERS)


def _search_api():
    """The fast-flights names :meth:`GoogleFlightsSource.search` uses.

    Raises ImportError when the installed fast-flights lacks them (fast-flights 3).
    """
    from fast_flights import (
        FlightData,
        Passengers,
        create_filter,
        get_flights_from_filter,
    )

    return FlightData, Passengers, create_filter, get_flights_from_filter


def _installed_version(distribution: str) -> str | None:
    """The installed version of ``distribution``, or None when it is not installed."""
    try:
        return version(distribution)
    except PackageNotFoundError:
        return None


def _major(version_str: str | None) -> int:
    """The leading number of a version string; -1 when there is none.

    >>> _major('0.15.0'), _major('2.0.2'), _major(None), _major('dev')
    (0, 2, -1, -1)
    """
    m = re.match(r"\d+", version_str or "")
    return int(m.group()) if m else -1


def _convert_flight(flight, request: SearchRequest) -> FlightOffer | None:
    """Convert a fast-flights Flight object to a normalized FlightOffer."""
    price = _parse_price(flight.price)
    if price is None:
        return None

    dep_time_24h = _parse_12h_time(flight.departure)
    arr_time_24h = _parse_12h_time(flight.arrival)

    dep_dt = f"{request.departure_date}T{dep_time_24h}:00" if dep_time_24h else ""

    # Handle next-day arrival (arrival_time_ahead like "+1")
    arr_date = request.departure_date
    if flight.arrival_time_ahead and "+" in flight.arrival_time_ahead:
        try:
            days_ahead = int(flight.arrival_time_ahead.replace("+", "").strip())
            # Naive by design: a calendar date, local at the airport (see Segment).
            base = datetime.strptime(request.departure_date, "%Y-%m-%d")
            arr_date = (base + timedelta(days=days_ahead)).strftime("%Y-%m-%d")
        except (ValueError, TypeError):
            pass

    arr_dt = f"{arr_date}T{arr_time_24h}:00" if arr_time_24h else ""

    duration = _parse_duration(flight.duration)
    stops = flight.stops if isinstance(flight.stops, int) else 0

    # Use first airline name as carrier; full list goes in FlightOffer.airlines
    first_airline = flight.name.split(",")[0].strip() if flight.name else "Unknown"

    outbound = Itinerary(
        segments=[
            Segment(
                departure_airport=request.origin,
                arrival_airport=request.destination,
                departure_time=dep_dt,
                arrival_time=arr_dt,
                carrier=first_airline,
                carrier_name=first_airline,
                duration_minutes=duration,
            )
        ],
        duration_minutes=duration,
    )

    airlines = (
        [a.strip() for a in flight.name.split(",") if a.strip()] if flight.name else []
    )

    return FlightOffer(
        source="google_flights",
        outbound=outbound,
        price=price,
        currency=request.currency,
        airlines=airlines,
        raw={
            "is_best": flight.is_best,
            "stops": stops,
            "delay": flight.delay,
            "arrival_time_ahead": flight.arrival_time_ahead,
        },
    )


def _parse_price(price_str: str) -> float | None:
    """Parse a price string like '$342' or '€1,234' to a float; None if no price.

    fast-flights gives ``"0"`` for a row without a price, so 0 is no price.

    >>> _parse_price('$342')
    342.0
    >>> _parse_price('€1,234')
    1234.0
    >>> _parse_price('')
    >>> _parse_price('0')
    """
    if not price_str:
        return None
    cleaned = re.sub(r"[^\d.]", "", price_str.replace(",", ""))
    if not cleaned:
        return None
    try:
        price = float(cleaned)
    except ValueError:
        return None
    return price if price > 0 else None


def _parse_12h_time(time_str: str) -> str:
    """Extract and parse a 12-hour time to 24-hour HH:MM format.

    Handles both bare times and Google Flights format with date context
    like '6:55 PM on Wed, Jul 1'.

    >>> _parse_12h_time('8:00 AM')
    '08:00'
    >>> _parse_12h_time('1:30 PM')
    '13:30'
    >>> _parse_12h_time('12:00 AM')
    '00:00'
    >>> _parse_12h_time('12:45 PM')
    '12:45'
    >>> _parse_12h_time('6:55 PM on Wed, Jul 1')
    '18:55'
    """
    if not time_str:
        return ""
    # Extract the H:MM AM/PM portion from the string
    m = re.search(r"(\d{1,2}:\d{2})\s*(AM|PM|am|pm)", time_str)
    if m:
        try:
            # Only reformats a local clock time (12h -> 24h); no zone is implied.
            dt = datetime.strptime(f"{m.group(1)} {m.group(2).upper()}", "%I:%M %p")
            return dt.strftime("%H:%M")
        except ValueError:
            pass
    # Fallback: try as 24-hour format
    m = re.search(r"(\d{1,2}:\d{2})", time_str)
    if m:
        return m.group(1).zfill(5)
    return ""


def _parse_duration(duration_str: str) -> int | None:
    """Parse a duration string like '5 hr 30 min' to total minutes.

    >>> _parse_duration('5 hr 30 min')
    330
    >>> _parse_duration('2 hr')
    120
    >>> _parse_duration('45 min')
    45
    """
    if not duration_str:
        return None
    hours_match = re.search(r"(\d+)\s*h", duration_str)
    mins_match = re.search(r"(\d+)\s*m", duration_str)
    hours = int(hours_match.group(1)) if hours_match else 0
    minutes = int(mins_match.group(1)) if mins_match else 0
    total = hours * 60 + minutes
    return total if total > 0 else None
