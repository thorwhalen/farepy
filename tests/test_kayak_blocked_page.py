"""A Kayak page with no results is a failure unless the page says there are none (#11).

``KayakSource.search`` runs against a stand-in for playwright: no browser, no network.
"""

import sys
import types

import pytest

from farepy import core
from farepy.base import SearchRequest
from farepy.sources import kayak_source
from farepy.sources.kayak_source import KayakSource

ONE_WAY = SearchRequest(origin="MRS", destination="REK", departure_date="2026-04-18")
CARD = "Icelandair\n06:30 – 10:45\n4h 15m\n€ 312"


class _Card:
    def inner_text(self):
        return CARD

    def query_selector(self, selector):
        return None


class _Page:
    """A page with this text, whose ``cards`` and ``waits_for`` match these selectors."""

    def __init__(self, text="", *, cards=None, waits_for=None):
        self.text, self.cards, self.waits_for = text, cards, waits_for
        self.waits = 0

    def goto(self, *_, **__):
        pass

    def evaluate(self, _):
        pass

    def wait_for_selector(self, selector, **_):
        self.waits += 1
        if self.waits_for not in selector.split(", "):
            raise TimeoutError(selector)

    def query_selector(self, _):
        return None

    def query_selector_all(self, selector):
        return [_Card()] if self.cards and self.cards in selector else []

    def inner_text(self, selector):
        assert selector == "body"
        if self.text is None:
            raise RuntimeError("the page went away")
        return self.text


@pytest.fixture
def kayak_shows(monkeypatch):
    closed = []

    def _shows(page):
        context = types.SimpleNamespace(
            new_page=lambda: page, close=lambda: closed.append("context")
        )
        browser = types.SimpleNamespace(
            new_context=lambda **_: context, close=lambda: closed.append("browser")
        )

        class _Playwright:
            chromium = types.SimpleNamespace(launch=lambda **_: browser)

            def __enter__(self):
                return self

            def __exit__(self, *_):
                pass

        module = types.ModuleType("playwright.sync_api")
        module.sync_playwright = _Playwright
        monkeypatch.setitem(sys.modules, "playwright", types.ModuleType("playwright"))
        monkeypatch.setitem(sys.modules, "playwright.sync_api", module)
        return closed

    monkeypatch.setattr(kayak_source.time, "sleep", lambda _: None)
    return _shows


@pytest.mark.parametrize(
    "text",
    [
        "Please confirm that you are a real KAYAK user",
        "Access denied",
        "Sorry, no robots. Flights to Reykjavik",
        "Something went wrong. Flexible fares: no flight change fees",
        "Verify you are human. We can't find any results because of unusual traffic",
        "",
        None,
    ],
)
def test_a_page_without_results_that_does_not_say_so_is_a_failure(kayak_shows, text):
    page = _Page(text)
    closed = kayak_shows(page)
    with pytest.raises(RuntimeError, match="Kayak: the page has no results"):
        KayakSource().search(ONE_WAY)
    assert closed == ["context", "browser"]
    assert page.waits == 1  # one timeout, not one per selector


@pytest.mark.parametrize(
    "text",
    [
        "No flights found",
        "Filters\nNo matching results found for this search",
        "We couldn\u2019t find any flights for these dates",
    ],
)
def test_a_page_that_says_there_are_none_is_an_empty_answer(kayak_shows, text):
    kayak_shows(_Page(text))
    assert KayakSource().search(ONE_WAY) == []


def test_an_empty_results_list_is_an_empty_answer(kayak_shows):
    kayak_shows(_Page("MRS - REK", waits_for='[class*="Flights-Results"]'))
    assert KayakSource().search(ONE_WAY) == []


@pytest.mark.parametrize("cards", ["data-resultid", "FlightResultItem"])
def test_late_cards_are_read_even_when_no_selector_appeared_in_time(kayak_shows, cards):
    kayak_shows(_Page("MRS - REK", cards=cards))
    (offer,) = KayakSource().search(ONE_WAY)
    assert offer.price == 312.0


def test_a_blocked_page_is_reported_and_not_cached(kayak_shows, tmp_path):
    kayak_shows(_Page("Access denied"))
    result = core.search_flights(
        "MRS-REK", "2026-04-18", sources=["kayak"], cache_dir=str(tmp_path)
    )
    assert "no results" in result["sources_failed"]["kayak"]
    assert list(tmp_path.glob("*.json")) == []
