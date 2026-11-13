"""F169 / CL-686 (R-CL686-1, RULED by Hussain 2026-11-13, "1"): the frozen,
committed list of CL-483's residue rows, read by the one door
`market_data.read_vintages`. No ledger row is edited; a listing is undone by
an appended restore. research/R-CL686-vintage-ledger-residue.md.
"""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys

import pytest

from adaptive_apex.data_vendors import market_data as md

REPO = pathlib.Path(__file__).resolve().parents[1]
TOOL = REPO / "tools" / "vintage_residue.py"


def _text(first: str, n: int) -> str:
    import datetime as dt
    d0 = dt.date.fromisoformat(first)
    return "date,value\n" + "".join(f"{d0 + dt.timedelta(days=i)},{1 + i / 100:.4f}\n"
                                    for i in range(n))


@pytest.fixture
def world(tmp_path, monkeypatch):
    """A root series whose ledger the old shared key polluted: two true
    publishes, then an fx-candle store row LAST (the CHFZAR shape)."""
    cache = tmp_path / "cache"
    cache.mkdir()
    monkeypatch.setattr(md, "CACHE", cache)
    manifest = tmp_path / "vintage_residue.jsonl"
    monkeypatch.setattr(md, "RESIDUE_MANIFEST", manifest)
    s = cache / "X_FOREX_daily.csv"
    md._publish(s, _text("2000-01-03", 300), {"vendor": "EODHD", "observed_at": "2026-01-01T00:00:00+00:00"})
    md._publish(s, _text("2000-01-03", 301), {"vendor": "EODHD", "observed_at": "2026-01-02T00:00:00+00:00"})
    md._record_vintage(s, _text("2026-07-01", 3), {"vendor": "eodhd-intraday-1m",
                                                   "observed_at": "2026-12-01T00:00:00+00:00"})
    return cache, s, manifest


def _tool(*args, cache, manifest):
    return subprocess.run([sys.executable, str(TOOL), *args, "--cache", str(cache),
                           "--manifest", str(manifest)],
                          capture_output=True, text=True, encoding="utf-8", cwd=str(REPO))


def test_cl686_plant_a_listed_residue_row_is_read_by_no_reader_and_the_writer(world):
    cache, s, manifest = world
    r = _tool("classify", "--on", "2026-11-13", "--write", cache=cache, manifest=manifest)
    assert r.returncode == 0, r.stdout + r.stderr
    assert [e["class"] for e in map(json.loads, manifest.read_text().splitlines())] == ["store_vendor"]
    seen = md.read_vintages(s)
    assert all(v.get("vendor") == "EODHD" for v in seen) and len(seen) == 2
    # the writer compares the next publish with the last TRUE row, not the store's
    md._publish(s, _text("2000-01-03", 302), {"vendor": "EODHD", "observed_at": "2026-01-03T00:00:00+00:00"})
    last = md.read_vintages(s)[-1]
    assert last["previous_digest"] == seen[-1]["digest"]
    assert (last["change"] or {}).get("kind") == "EXTENDED"
    # the record itself is untouched: every row is still there as written
    assert len(md.read_vintages(s, as_recorded=True)) == 4


def test_cl686_twin_an_unlisted_ledger_reads_exactly_as_recorded(world):
    cache, s, manifest = world
    assert md.read_vintages(s) == md.read_vintages(s, as_recorded=True)
    assert len(md.read_vintages(s)) == 3


def test_cl686_a_listing_whose_identity_differs_strikes_nothing(world):
    cache, s, manifest = world
    manifest.write_text(json.dumps({"ledger": "X_FOREX_daily.jsonl", "row": 2,
                                    "digest": "not-this-row", "observed_at": "2026-12-01T00:00:00+00:00"}) + "\n",
                        encoding="utf-8")
    assert len(md.read_vintages(s)) == 3


def test_cl686_a_restore_appended_brings_the_row_back(world):
    cache, s, manifest = world
    assert _tool("classify", "--on", "2026-11-13", "--write", cache=cache, manifest=manifest).returncode == 0
    assert len(md.read_vintages(s)) == 2
    r = _tool("restore", "--on", "2026-11-14", "--ledger", "X_FOREX_daily.jsonl", "--row", "2",
              "--why", "planted misclassification", cache=cache, manifest=manifest)
    assert r.returncode == 0, r.stdout + r.stderr
    assert len(md.read_vintages(s)) == 3
    assert len(manifest.read_text().splitlines()) == 2          # appended, never edited


def test_cl686_classify_never_lists_an_orphan_ledger_and_is_idempotent(world):
    cache, s, manifest = world
    (cache / "vintages" / "ORPHAN_US_splits.jsonl").write_text(
        json.dumps({"vendor": "eodhd-intraday-1m", "digest": "d", "observed_at": None}) + "\n", encoding="utf-8")
    _tool("classify", "--on", "2026-11-13", "--write", cache=cache, manifest=manifest)
    _tool("classify", "--on", "2026-11-13", "--write", cache=cache, manifest=manifest)
    entries = [json.loads(l) for l in manifest.read_text().splitlines()]
    assert [e["ledger"] for e in entries] == ["X_FOREX_daily.jsonl"]
