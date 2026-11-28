"""Stage-6 presence seeding — the pre-registered recut and documented tiers.

Pins: the attempt/hit/exclusion vocabulary exactly as pre-registered (an
unrecognised outcome is a refusal, never a guess), zero performance text in
any produced record (the constructor enforces it and these fixtures prove
the paths), tier-2's citations riding from the inventory, and the tier-1a
posture check reading field NAMES only.
"""

from __future__ import annotations

import json

import pytest

from adaptive_apex.prospecting.presence_seeding import (
    SeedingMisuse,
    documented_from_inventory,
    legacy_field_inventory,
    recut_from_bg_progress,
)


def _write_ledger(tmp_path, rows):
    p = tmp_path / "bg_progress.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    return p


def test_recut_counts_hits_misses_and_excludes_the_unasked(tmp_path):
    p = _write_ledger(tmp_path, [
        {"cell": "BTC-USD.CC|trend", "outcome": "judged: FAILED"},
        {"cell": "BTC-USD.CC|trend", "outcome": "pilot: killed"},
        {"cell": "BTC-USD.CC|trend", "outcome": "screen: absent"},
        {"cell": "BTC-USD.CC|value", "outcome": "screen: absent"},
        {"cell": "BTC-USD.CC|trend", "outcome": "toll gate: 1bps < cost"},
        {"cell": "BTC-USD.CC|trend", "outcome": "infeasible window ex ante"},
        {"cell": "BTC-USD.CC|trend", "outcome": "no data"},
        {"cell": "BTC-USD.CC|trend", "outcome": "seeded: legacy cell credited"},
        {"cell": "BTC-USD.CC|trend", "outcome": "gate: 151 bars < 504"},
    ])
    records = recut_from_bg_progress(p, recut_on="2026-09-02")
    by_key = {(r.family, r.instrument): r for r in records}
    trend = by_key[("trend", "BTC-USD.CC")]
    assert (trend.n_attempts, trend.n_hits, trend.present) == (3, 2, True)
    value = by_key[("value", "BTC-USD.CC")]
    assert (value.n_attempts, value.n_hits, value.present) == (1, 0, False)
    assert trend.tier == "recut"
    assert trend.data_snapshot_hash.startswith("sha256:")


def test_a_judged_failed_cell_is_a_presence_hit_not_a_miss(tmp_path):
    """The P-R35 distinction the pre-registration draws: profitability
    failing the judge does not erase that the screen found presence."""
    p = _write_ledger(tmp_path, [
        {"cell": "AMD.US|ma_cross", "outcome": "judged: FAILED"}])
    (r,) = recut_from_bg_progress(p, recut_on="2026-09-02")
    assert r.present and r.n_hits == 1


def test_an_unrecognised_outcome_is_refused_never_guessed(tmp_path):
    p = _write_ledger(tmp_path, [
        {"cell": "X|trend", "outcome": "vibes: good"}])
    with pytest.raises(SeedingMisuse, match="re-registration"):
        recut_from_bg_progress(p, recut_on="2026-09-02")


def test_intervals_aggregate_to_one_family_instrument_record(tmp_path):
    p = _write_ledger(tmp_path, [
        {"cell": "LINK-USD.CC|macd|@1h|2026-09-01 20:00",
         "outcome": "screen: absent"},
        {"cell": "LINK-USD.CC|macd", "outcome": "judged: FAILED"},
    ])
    records = recut_from_bg_progress(p, recut_on="2026-09-02")
    assert len(records) == 1
    assert records[0].n_attempts == 2 and records[0].n_hits == 1


def test_documented_tier_carries_the_inventory_citations():
    records = documented_from_inventory(recorded_on="2026-09-02")
    by_key = {(r.family, r.instrument): r for r in records}
    trend_eq = by_key[("trend", "class:equity")]
    assert "Moskowitz" in trend_eq.source_citation
    assert trend_eq.tier == "documented" and trend_eq.present
    breakout = by_key[("breakout", "class:crypto")]
    assert "grade B" in breakout.note and "never decides" in breakout.note
    # The equity cross-section effects never seed crypto (the mapping's rule).
    assert ("value", "class:crypto") not in by_key


def test_legacy_inventory_reads_field_names_only(tmp_path):
    d = tmp_path / "maf99"
    d.mkdir()
    (d / "post_test.jsonl").write_text(json.dumps(
        {"measured": {"deflated_t_and_pbo": "SR=1 DSR=1",
                      "return_over_maxdd": 2.2}}), encoding="utf-8")
    inv = legacy_field_inventory(tmp_path)
    assert set(inv) == {"deflated_t_and_pbo", "return_over_maxdd"}
    assert all(isinstance(v, int) for v in inv.values())  # counts, no values


def _counts(records):
    return {(r.family, r.instrument): (r.n_attempts, r.n_hits, r.present)
            for r in records}


def test_plant_a_holdout_discipline_row_changes_no_count(tmp_path):
    """CL-459, the FOURTH dated section (addendum 1000, option C): the holdout
    judge's refusal to look again is EXCLUDED, so a ledger with every
    decision kind planted on the same cells reads exactly as one without."""
    from adaptive_apex.research.holdout_discipline import DECISIONS
    base = [
        {"cell": "USDJPY.FOREX|value|@4h", "outcome": "judged: FAILED"},
        {"cell": "USDJPY.FOREX|value|@4h", "outcome": "screen: absent"},
        {"cell": "SGDCAD.FOREX|trend", "outcome": "pilot: killed"},
    ]
    planted = base + [
        {"cell": cell, "outcome": f"holdout discipline: {d}"}
        for d in DECISIONS
        for cell in ("USDJPY.FOREX|value|@4h", "SGDCAD.FOREX|trend",
                     "AIQUY.US|divergence")]
    clean = recut_from_bg_progress(_write_ledger(tmp_path, base),
                                   recut_on="2026-10-29")
    (tmp_path / "p").mkdir()
    dirty = recut_from_bg_progress(_write_ledger(tmp_path / "p", planted),
                                   recut_on="2026-10-29")
    assert _counts(dirty) == _counts(clean)
    # a cell whose ONLY rows are holdout refusals gets no record at all
    assert ("divergence", "AIQUY.US") not in _counts(dirty)


def test_twin_the_exclusion_is_that_prefix_only_and_the_vocabulary_still_refuses(tmp_path):
    """The twin: the re-ruling moved one prefix, nothing else. A kind the
    file does not name, even one that looks like the holdout judge's, is
    still refused rather than guessed."""
    for outcome in ("holdout review: PASS_STANDS", "holdout discipline PASS",
                    "Holdout discipline: PASS_STANDS"):
        p = _write_ledger(tmp_path, [{"cell": "X|trend", "outcome": outcome}])
        with pytest.raises(SeedingMisuse, match="re-registration"):
            recut_from_bg_progress(p, recut_on="2026-10-29")
