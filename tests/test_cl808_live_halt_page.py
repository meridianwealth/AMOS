"""F16 / CL-808 (c), register L12 (c): a live halt pages a person.

Before this the alerts layer read the live state for one condition only,
`stuck_entry` (ENTRY_SUBMITTED for longer than four hours). The lifecycle's
ERROR state, which is where `on_entry_ended` puts a HALT after repeated
unfilled entries, a short fill below the venue's minimum, an unsupported
partial and (since CL-808 (b)) a zero fill the trade ledger contradicts, and
the bot's own `refusal_halt` after repeated permanent refusals, are all
persisted in `data/live_state.json` and were read by nothing that reaches a
person. A halted live engine then reads as a quiet strategy (CL-63).
Research: research/R-CL808-corroborated-flat-and-halt-page.md.
"""
from __future__ import annotations

import json
import os

from adaptive_apex.alerts import rules, wording


def _write_state(root, *, state="FLAT", last_error=None, refusal_halt=None, symbol="BTC-USD"):
    os.makedirs(os.path.join(root, "data"), exist_ok=True)
    body = {"saved_ts": 1.0, "schema_version": "live_state_v1",
            "state": {"lifecycle": {"symbol": symbol, "state": state,
                                    "last_error": last_error, "entry_order_id": None,
                                    "metadata": {}},
                      "refusal_halt": refusal_halt}}
    with open(os.path.join(root, "data", "live_state.json"), "w", encoding="utf-8") as fh:
        json.dump(body, fh)


def _evaluated(root):
    cands, _diags = rules.evaluate(str(root), now=10_000.0, day="2026-11-18")
    return [c for c in cands if c.key.startswith("live_halt:")]


# ------------------------------------------------------------ plants (RED on HEAD)
def test_a_lifecycle_halt_pages_p0(tmp_path):
    _write_state(tmp_path, state="ERROR",
                 last_error="halted: 3 consecutive entries ended unfilled (the last E3, CANCELLED)")
    got = _evaluated(tmp_path)
    assert [c.tier for c in got] == ["P0"], got
    assert "3 consecutive entries ended unfilled" in " ".join(got[0].lines)


def test_a_refusal_halt_pages_p0(tmp_path):
    _write_state(tmp_path, refusal_halt="3 consecutive permanent refusals (last ['EOrder:Insufficient funds'])")
    got = _evaluated(tmp_path)
    assert [c.tier for c in got] == ["P0"], got
    assert "permanent refusals" in " ".join(got[0].lines)


# ------------------------------------------------------------ twins (GREEN on both)
def test_a_flat_book_with_no_halt_pages_nothing(tmp_path):
    _write_state(tmp_path)
    assert _evaluated(tmp_path) == []


def test_no_live_book_pages_nothing(tmp_path):
    assert _evaluated(tmp_path) == []


# ------------------------------------------------------------ beyond the check
def test_both_halts_page_separately_and_keys_are_stable(tmp_path):
    _write_state(tmp_path, state="ERROR", last_error="entry E1 ended CANCELLED with 0.4 filled",
                 refusal_halt="3 consecutive permanent refusals")
    got = _evaluated(tmp_path)
    keys = sorted(c.key for c in got)
    assert len(keys) == 2 and len(set(keys)) == 2
    assert keys == sorted(c.key for c in _evaluated(tmp_path))   # dedup key repeats


def test_a_new_halt_reason_is_a_new_page(tmp_path):
    _write_state(tmp_path, state="ERROR", last_error="reason one")
    k1 = _evaluated(tmp_path)[0].key
    _write_state(tmp_path, state="ERROR", last_error="reason two")
    assert _evaluated(tmp_path)[0].key != k1


def test_the_halt_page_is_in_plain_words(tmp_path):
    _write_state(tmp_path, state="ERROR", last_error="x", refusal_halt="y")
    for c in _evaluated(tmp_path):
        what = wording.plain(c)
        assert what[0] != "(not yet put in plain words)", c.key
        assert "re-enable" in " ".join(what) or "re-enables" in " ".join(what)
