"""A price of 0 is no offer, a failure is reported in one line, cache files are whole.

Each test builds its own stub or file; nothing is fetched.
"""

import json
import os
import stat
import threading
import types
from pathlib import Path

import farepy.sources
import pytest

from farepy import cache, core
from farepy.base import FlightOffer, Itinerary, SearchRequest, SearchResult, Segment
from farepy.sources import google_flights_source as gf
from farepy.util import MAX_MESSAGE_CHARS

REQUEST = SearchRequest(origin="MRS", destination="REK", departure_date="2026-04-18")


# --- Google Flights: a price of 0 ---------------------------------------------------


def _google_row(price):
    return types.SimpleNamespace(
        is_best=False, name="easyJet", departure="8:05 AM", arrival="11:40 AM",
        arrival_time_ahead="", duration="3 hr 35 min", stops=0, delay=None, price=price,
    )


def test_a_row_priced_0_is_dropped():
    assert gf._convert_flight(_google_row("0"), REQUEST) is None
    assert gf._convert_flight(_google_row("€0"), REQUEST) is None


def test_a_cheap_row_is_kept():
    assert gf._convert_flight(_google_row("€1"), REQUEST).price == 1.0


# --- a source's failure in one line ---------------------------------------------------


def _failing_source(name, error):
    class Failing:
        def __init__(self, **_kwargs):
            pass

        def is_available(self):
            return True, "ready"

        def search(self, request):
            raise error

    Failing.name = name
    return Failing


def _search_with(monkeypatch, tmp_path, *stubs):
    registry = {stub.name: stub for stub in stubs}
    monkeypatch.setattr(farepy.sources, "ALL_SOURCES", registry)
    monkeypatch.setattr(core, "ALL_SOURCES", registry)
    return core.search_flights(
        "MRS-REK", "2026-04-18", sources=list(registry), cache_dir=str(tmp_path)
    )


def test_a_page_long_error_is_cut_to_one_line(monkeypatch, tmp_path):
    page = "No flights found:\n" + "<div>row</div>\n" * 20_000  # an invented page
    result = _search_with(monkeypatch, tmp_path, _failing_source("alpha", RuntimeError(page)))
    assert result["sources_failed"] == {"alpha": "No flights found:"}


def test_a_long_single_line_error_is_capped(monkeypatch, tmp_path):
    words = "No flights found: " + "EN * Deutsch * English * " * 1_000
    result = _search_with(monkeypatch, tmp_path, _failing_source("alpha", RuntimeError(words)))
    message = result["sources_failed"]["alpha"]
    assert message.startswith("No flights found: EN")
    assert len(message) == MAX_MESSAGE_CHARS
    assert message.endswith("…")


# --- cache files are written whole -------------------------------------------------


def _result(price=100.0, *, n_offers=1):
    seg = Segment("MRS", "REK", "2026-04-18T06:30:00", "2026-04-18T10:45:00", "FI")
    offer = FlightOffer(
        source="alpha", outbound=Itinerary(segments=[seg]), price=price,
        currency="EUR", airlines=["FI"],
    )
    return SearchResult(
        request=REQUEST, offers=[offer] * n_offers, sources_queried=["alpha"],
        sources_failed={}, searched_at="2999-01-01T00:00:00Z",
    )


def test_put_cache_leaves_only_the_entry(tmp_path):
    fname = cache.put_cache(_result(), ["alpha"], cache_dir=str(tmp_path))
    fname_again = cache.put_cache(_result(200.0), ["alpha"], cache_dir=str(tmp_path))
    assert fname == fname_again
    assert [p.name for p in tmp_path.iterdir()] == [fname]
    assert json.loads((tmp_path / fname).read_text())["offers"][0]["price"] == 200.0


def test_a_failed_write_keeps_the_old_entry_and_no_temporary_file(tmp_path, monkeypatch):
    fname = cache.put_cache(_result(), ["alpha"], cache_dir=str(tmp_path))

    def _refuse(src, dst):
        raise OSError("disk full")

    monkeypatch.setattr(cache.os, "replace", _refuse)
    with pytest.raises(OSError, match="disk full"):
        cache.put_cache(_result(200.0), ["alpha"], cache_dir=str(tmp_path))
    assert [p.name for p in tmp_path.iterdir()] == [fname]
    assert json.loads((tmp_path / fname).read_text())["offers"][0]["price"] == 100.0


def test_readers_never_see_a_half_written_entry(tmp_path):
    big = [_result(float(p), n_offers=300) for p in (100, 200)]
    fname = cache.put_cache(big[0], ["alpha"], cache_dir=str(tmp_path))
    path = tmp_path / fname
    stop = threading.Event()
    errors, writer_errors = [], []

    def _write():
        i = 0
        try:
            while not stop.is_set():
                cache.put_cache(big[i % 2], ["alpha"], cache_dir=str(tmp_path))
                i += 1
        except Exception as e:  # reported below: a thread's error is otherwise lost
            writer_errors.append(e)

    writer = threading.Thread(target=_write)
    writer.start()
    try:
        for _ in range(300):
            try:
                json.loads(path.read_text())
            except ValueError as e:
                errors.append(e)
    finally:
        stop.set()
        writer.join()
    assert errors == [] and writer_errors == []


def test_clear_cache_skips_a_file_removed_meanwhile(tmp_path, monkeypatch):
    cache.put_cache(_result(), ["alpha"], cache_dir=str(tmp_path))
    gone = tmp_path / "2026-01-01_AAA_BBB_000000000000.json"
    real_glob = Path.glob

    def _glob_with_a_vanished_file(self, pattern):
        return [gone, *real_glob(self, pattern)]

    monkeypatch.setattr(Path, "glob", _glob_with_a_vanished_file)
    assert cache.clear_cache(cache_dir=str(tmp_path)) == {"cleared": 1}


@pytest.mark.skipif(os.name != "posix", reason="file modes are POSIX")
@pytest.mark.parametrize("umask", [0o022, 0o027])
def test_an_entry_keeps_the_mode_of_a_plain_write(tmp_path, umask):
    previous = os.umask(umask)  # set after import: the mode must follow it
    try:
        fname = cache.put_cache(_result(), ["alpha"], cache_dir=str(tmp_path))
        plain = tmp_path / "plain.txt"
        plain.write_text("x")
    finally:
        os.umask(previous)
    mode = stat.S_IMODE(os.stat(tmp_path / fname).st_mode)
    assert mode == stat.S_IMODE(os.stat(plain).st_mode) == 0o666 & ~umask


def test_one_line_refuses_a_cap_below_one():
    from farepy.util import one_line

    with pytest.raises(ValueError, match="max_chars"):
        one_line("anything", max_chars=0)
