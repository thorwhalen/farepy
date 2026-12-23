"""After a failure, only the sources that failed are asked again (#12)."""

import json
from collections import Counter
from datetime import datetime, timedelta, timezone

import pytest

import farepy.sources
from farepy import cache, core
from farepy.base import FlightOffer, Itinerary, Segment


def _offer(source, price):
    seg = Segment("MRS", "REK", "2026-04-18T06:30:00", "2026-04-18T10:45:00", "FI")
    return FlightOffer(source, Itinerary([seg]), price, "EUR", ["FI"], raw={"k": "v"})


@pytest.fixture
def sources(monkeypatch):
    """``sources.answers[name]`` is what a source answers: a list of prices, or an error."""

    class Sources:
        answers = {}
        asked = Counter()

        def search(self, *names, **kwargs):
            self.asked.clear()
            return core.search_flights(
                "MRS-REK", "2026-04-18", sources=list(names), **kwargs
            )

    control = Sources()

    def _source(name):
        class Stub:
            def search(self, request):
                control.asked[name] += 1
                answer = control.answers[name]
                if isinstance(answer, Exception):
                    raise answer
                return [_offer(name, price) for price in answer]

        return Stub

    registry = {name: _source(name) for name in ("a", "b", "c")}
    monkeypatch.setattr(farepy.sources, "ALL_SOURCES", registry)
    monkeypatch.setattr(core, "ALL_SOURCES", registry)
    return control


def _prices(result):
    return [(o["source"], o["price"]) for o in result["offers"]]


def _age_all(folder, hours):
    old = datetime.now(timezone.utc) - timedelta(hours=hours)
    stamp = old.strftime("%Y-%m-%dT%H:%M:%SZ")
    for path in folder.glob("*.json"):
        path.write_text(json.dumps({**json.loads(path.read_text()), "searched_at": stamp}))
    return stamp


def test_only_the_sources_that_failed_are_asked_again(sources, tmp_path):
    where = dict(cache_dir=str(tmp_path))
    sources.answers.update(a=[30.0], b=[10.0, 50.0], c=RuntimeError("no flights parsed"))
    sources.search("a", "b", "c", **where)
    assert sources.asked == {"a": 1, "b": 1, "c": 1}

    for _ in range(2):  # it goes on failing: the others are left in peace
        again = sources.search("a", "b", "c", **where)
        assert sources.asked == {"c": 1}
        assert _prices(again) == [("b", 10.0), ("a", 30.0), ("b", 50.0)]
        assert again["sources_failed"] == {"c": "no flights parsed"}
        assert again["sources_queried"] == ["a", "b", "c"]
        assert again["cached"] is False
        assert all(o["raw"] is None for o in again["offers"])  # there, but not kept

    sources.answers["c"] = [20.0]
    complete = sources.search("a", "b", "c", **where)
    assert sources.asked == {"c": 1} and complete["sources_failed"] == {}
    whole = [("b", 10.0), ("c", 20.0), ("a", 30.0), ("b", 50.0)]
    assert _prices(complete) == whole

    stored = sources.search("a", "b", "c", **where)
    assert not sources.asked and stored["cached"] is True and _prices(stored) == whole


def test_no_flights_is_an_answer_and_is_kept(sources, tmp_path):
    sources.answers.update(a=[], b=RuntimeError("down"))
    sources.search("a", "b", cache_dir=str(tmp_path))
    sources.search("a", "b", cache_dir=str(tmp_path))
    assert sources.asked == {"b": 1}


def test_a_kept_answer_keeps_its_age(sources, tmp_path):
    where = dict(cache_dir=str(tmp_path))
    sources.answers.update(a=[30.0], b=RuntimeError("down"))
    sources.search("a", "b", **where)
    stamp = _age_all(tmp_path, hours=20)
    sources.answers["b"] = [10.0]
    assert sources.search("a", "b", **where)["searched_at"] == stamp
    assert sources.search("a", "b", **where)["cached"] is True
    _age_all(tmp_path, hours=25)
    sources.search("a", "b", **where)
    assert sources.asked == {"a": 1, "b": 1}  # both are past the 24 hours


def test_a_late_answer_keeps_its_own_age(sources, tmp_path):
    """The whole result expires with its oldest part; the newer part does not."""
    where = dict(cache_dir=str(tmp_path))
    sources.answers.update(a=[30.0], b=RuntimeError("down"))
    sources.search("a", "b", **where)
    _age_all(tmp_path, hours=23)
    sources.answers["b"] = [10.0]
    sources.search("a", "b", **where)
    sources.answers["b"] = RuntimeError("429")
    result = sources.search("a", "b", cache_ttl_hours=22, **where)
    assert sources.asked == {"a": 1}
    assert _prices(result) == [("b", 10.0), ("a", 30.0)]


@pytest.mark.parametrize(
    "stored",
    [
        "[]",
        "null",
        "{not json",
        '{"offers": []}',
        '{"offers": [], "searched_at": ""}',
        '{"offers": [], "searched_at": "0-garbage"}',
        '{"offers": [], "searched_at": 5}',
        '{"offers": null, "searched_at": "2999-01-01T00:00:00Z"}',
        '{"offers": [{"price": null}], "searched_at": "2999-01-01T00:00:00Z"}',
        b"\xff\xfe",
    ],
)
def test_a_kept_answer_that_cannot_be_read_is_asked_again(sources, tmp_path, stored):
    where = dict(cache_dir=str(tmp_path))
    sources.answers.update(a=[30.0], b=RuntimeError("down"))
    sources.search("a", "b", **where)
    (path,) = tmp_path.glob("*.json")
    path.write_bytes(stored if isinstance(stored, bytes) else stored.encode())
    assert _prices(sources.search("a", "b", **where)) == [("a", 30.0)]
    assert sources.asked == {"a": 1, "b": 1}


def test_answers_kept_one_by_one_make_a_whole_search(sources, tmp_path):
    where = dict(cache_dir=str(tmp_path))
    sources.answers.update(a=[30.0], b=[10.0])
    sources.search("a", **where)
    sources.search("b", **where)
    both = sources.search("a", "b", **where)
    assert not sources.asked and both["cached"] is True
    assert _prices(both) == [("b", 10.0), ("a", 30.0)]


def test_time_filters_apply_to_kept_answers_and_are_not_stored(sources, tmp_path):
    where = dict(cache_dir=str(tmp_path))
    sources.answers.update(a=[30.0], b=RuntimeError("down"))
    for _ in range(2):
        late = sources.search("a", "b", outbound_departure_after="08:00", **where)
        assert late["offers"] == []
    assert _prices(sources.search("a", "b", **where)) == [("a", 30.0)]


def test_without_the_cache_nothing_is_kept_or_used(sources, tmp_path):
    where = dict(cache_dir=str(tmp_path))
    sources.answers.update(a=[30.0], b=RuntimeError("down"))
    sources.search("a", "b", use_cache=False, **where)
    assert list(tmp_path.iterdir()) == []
    sources.search("a", "b", **where)
    (entry,) = cache.list_cached_searches(cache_dir=str(tmp_path))
    assert entry["sources_queried"] == ["a"] and entry["num_offers"] == 1
    sources.search("a", "b", use_cache=False, **where)
    assert sources.asked == {"a": 1, "b": 1}
