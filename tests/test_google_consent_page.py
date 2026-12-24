"""Google's cookie consent page is named as such, not reported as "no flights".

fast-flights 2.2 raises ``RuntimeError("No flights found:\\n" + page)`` both when a
results page has no flights and when Google answered with its consent page. The
pages below are invented, shaped like what fast-flights quotes.
"""

import sys
import types

import pytest

import farepy.sources
from farepy import core
from farepy.base import SearchRequest
from farepy.sources import google_flights_source as gf
from farepy.sources.google_flights_source import (
    CONSENT_MESSAGE,
    GoogleConsentPage,
    GoogleFlightsSource,
)

REQUEST = SearchRequest(origin="MRS", destination="REK", departure_date="2026-04-18")

CONSENT_PAGE = """No flights found:
EN * Deutsch * English * Español * Français * Italiano

# Before you continue to Google

We use cookies and data to deliver and maintain Google services.

[More options](https://consent.google.com/ml?continue=https://www.google.com/travel/flights)
"""

EMPTY_RESULTS_PAGE = """No flights found:
Flights from Marseille to Reykjavik
Sat, Apr 18
No results returned.
"""


@pytest.fixture
def google_answers(monkeypatch):
    """Install a fake fast-flights whose search raises with the given page."""

    def _answer(page):
        def get_flights_from_filter(**_kw):
            raise RuntimeError(page)

        module = types.ModuleType("fast_flights")
        module.FlightData = module.Passengers = lambda **kw: kw
        module.create_filter = lambda **kw: kw
        module.get_flights_from_filter = get_flights_from_filter
        monkeypatch.setitem(sys.modules, "fast_flights", module)

    return _answer


def _search_flights(monkeypatch, tmp_path):
    registry = {"google_flights": GoogleFlightsSource}
    monkeypatch.setattr(farepy.sources, "ALL_SOURCES", registry)
    monkeypatch.setattr(core, "ALL_SOURCES", registry)
    return core.search_flights(
        "MRS-REK", "2026-04-18", sources=["google_flights"], cache_dir=str(tmp_path)
    )


def test_the_consent_page_is_its_own_error(google_answers):
    google_answers(CONSENT_PAGE)
    with pytest.raises(GoogleConsentPage, match="cookie consent") as raised:
        GoogleFlightsSource().search(REQUEST)
    assert isinstance(raised.value, RuntimeError)  # callers catching that still do
    assert "Before you continue" in str(raised.value.__cause__)  # the page is kept


def test_the_consent_page_is_named_in_the_search_result(google_answers, monkeypatch, tmp_path):
    google_answers(CONSENT_PAGE)
    result = _search_flights(monkeypatch, tmp_path)
    assert result["sources_failed"] == {"google_flights": CONSENT_MESSAGE}
    assert result["offers"] == []


def test_the_consent_page_is_recognised_by_its_link_alone(google_answers):
    page = "No flights found:\nEN * Deutsch\n[Mehr](https://consent.google.com/ml?hl=de)"
    google_answers(page)
    with pytest.raises(GoogleConsentPage):
        GoogleFlightsSource().search(REQUEST)


def test_an_empty_result_still_says_no_flights(google_answers, monkeypatch, tmp_path):
    google_answers(EMPTY_RESULTS_PAGE)
    with pytest.raises(RuntimeError) as raised:
        GoogleFlightsSource().search(REQUEST)
    assert not isinstance(raised.value, GoogleConsentPage)
    result = _search_flights(monkeypatch, tmp_path)
    assert result["sources_failed"] == {"google_flights": "No flights found:"}


def test_other_errors_pass_through(monkeypatch):
    def get_flights_from_filter(**_kw):
        raise ValueError("bad currency")

    module = types.ModuleType("fast_flights")
    module.FlightData = module.Passengers = lambda **kw: kw
    module.create_filter = lambda **kw: kw
    module.get_flights_from_filter = get_flights_from_filter
    monkeypatch.setitem(sys.modules, "fast_flights", module)
    with pytest.raises(ValueError, match="bad currency"):
        GoogleFlightsSource().search(REQUEST)
    assert gf._is_consent_page("bad currency") is False
