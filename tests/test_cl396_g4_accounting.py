"""F02 / CL-396 (2026-10-26): g4 accounts EVERY held-book member.

Before: a member `tail_correlations` formed no pair with — fewer than 60
shared dates, or a flat leg on the overlap — was skipped: in `book_size`, in
neither count, never named. Measured on the live estate, every intraday
candidate shared 0 dates with the daily book and read "thin tails" with zero
pairs unmeasured. The gate is `scripts/mc_cl396_g4_accounting.py`; the
research note `research/R-CL396-g4-accounting.md`.
"""
from __future__ import annotations

import ast
import datetime as dt
import json
import math
import random
from dataclasses import fields
from pathlib import Path

import pytest

from adaptive_apex.research import judge as J
from adaptive_apex.research.judge import (
    G4Record, G4Unmeasured, JudgeMisuse, UNMEASURED_CAUSES,
    g4_correlation_to_book, g4_persisted_fields)

REPO = Path(__file__).resolve().parents[1]


def _dates(n, start=dt.date(2015, 1, 5)):
    base = start.toordinal()
    return [dt.date.fromordinal(base + i).isoformat() for i in range(n)]


def _pair(n, rho, seed, crash_p=0.05):
    """A candidate and a member over the same n dates, tails co-moving."""
    rng = random.Random(seed)
    d = _dates(n)
    crash = [-3.0 if rng.random() < crash_p else 0.0 for _ in d]
    z = [rng.gauss(0, 1) for _ in d]
    cand = {x: (zz + k) * 0.01 for x, zz, k in zip(d, z, crash)}
    mem = {x: (rho * zz + math.sqrt(1 - rho * rho) * rng.gauss(0, 1) + k) * 0.01
           for x, zz, k in zip(d, z, crash)}
    return cand, mem


def _accounted(rec):
    return rec.measured_pairs + rec.unmeasured_pairs == rec.book_size


# --------------------------------------------------------------------------
# the row's own case, and each cause
# --------------------------------------------------------------------------

def test_the_rows_measured_case_now_accounts_both_members():
    """CL-396's measurement: a 300-day candidate against m1 (300 shared
    dates, weight 1.0) and m2 (10 shared dates, weight 5.0). HEAD returned
    book_size=2, unmeasured_pairs=1 and nothing for m2."""
    cand, m1 = _pair(300, 0.5, 1)
    m2 = {d: m1[d] for d in list(m1)[:10]}
    rec = g4_correlation_to_book(cand, held_book=[("m1", m1, 1.0), ("m2", m2, 5.0)])
    assert rec.book_size == 2 and rec.unmeasured_pairs == 2 and rec.measured_pairs == 0
    causes = {u.name: u.cause for u in rec.unmeasured_members}
    assert causes == {"m1": "thin_tail", "m2": "thin_overlap"}
    assert rec.unmeasured_weight_share == pytest.approx(1.0)
    assert "m2 thin_overlap (10 shared)" in rec.reason


def test_an_intraday_candidate_with_no_member_clock_reads_clock():
    """Re-pointed 2026-10-27 by F02 / CL-409 (session prod-49): this test read
    `calendar`, 0 shared, which was CL-409's own symptom. An intraday
    candidate is now compounded onto the member's days, and with no clock
    reading for the member it is held as `clock`, named — the cases with a
    clock are `tests/test_cl409_g4_intraday.py`."""
    cand_daily, mem = _pair(400, 0.6, 2)
    cand = {f"{d} {h:02d}:00": v / 4 for d, v in cand_daily.items() for h in (0, 6, 12, 18)}
    rec = g4_correlation_to_book(cand, held_book=[("daily", mem, 1.0)])
    (u,) = rec.unmeasured_members
    assert (u.cause, u.shared_dates, u.joint_observations) == ("clock", 400, None)
    assert u.detail and rec.correlation_to_book is None and _accounted(rec)


def test_a_member_flat_on_the_overlap_reads_degenerate():
    cand, _ = _pair(400, 0.6, 3)
    flat = {d: 0.0 for d in cand}
    rec = g4_correlation_to_book(cand, held_book=[("flat", flat, 1.0)])
    (u,) = rec.unmeasured_members
    assert u.cause == "degenerate" and u.shared_dates == 400


def test_a_short_shared_history_with_few_shared_days_is_thin_overlap_not_calendar():
    cand, mem = _pair(400, 0.6, 4)
    short = {d: mem[d] for d in list(mem)[:30]}
    rec = g4_correlation_to_book(cand, held_book=[("young", short, 1.0)])
    assert rec.unmeasured_members[0].cause == "thin_overlap"


def test_every_cause_is_in_the_closed_vocabulary():
    cand, mem = _pair(3000, 0.5, 5)
    book = [("long", mem, 1.0), ("young", {d: mem[d] for d in list(mem)[:20]}, 1.0),
            ("flat", {d: 0.0 for d in cand}, 1.0)]
    rec = g4_correlation_to_book(cand, held_book=book)
    assert {u.cause for u in rec.unmeasured_members} <= set(UNMEASURED_CAUSES)
    assert rec.measured_pairs == 1 and _accounted(rec)


# --------------------------------------------------------------------------
# weight, bounds, and the unchanged point
# --------------------------------------------------------------------------

def test_the_share_weighs_the_book_and_does_not_count_it():
    cand, mem = _pair(3000, 0.5, 6)
    young = {d: mem[d] for d in list(mem)[:20]}
    light = g4_correlation_to_book(cand, held_book=[("a", mem, 9.0), ("y", young, 1.0)])
    heavy = g4_correlation_to_book(cand, held_book=[("a", mem, 1.0), ("y", young, 9.0)])
    assert light.unmeasured_pairs == heavy.unmeasured_pairs == 1
    assert light.unmeasured_weight_share == pytest.approx(0.1)
    assert heavy.unmeasured_weight_share == pytest.approx(0.9)


def test_the_bounds_are_the_whole_book_mean_with_the_unmeasured_anywhere():
    cand, mem = _pair(3000, 0.5, 7)
    young = {d: mem[d] for d in list(mem)[:20]}
    rec = g4_correlation_to_book(cand, held_book=[("a", mem, 3.0), ("y", young, 1.0)])
    lo, hi = rec.correlation_bounds
    assert hi - lo == pytest.approx(2 * rec.unmeasured_weight_share)
    assert lo == pytest.approx((3.0 * rec.correlation_to_book - 1.0) / 4.0)
    assert hi == pytest.approx((3.0 * rec.correlation_to_book + 1.0) / 4.0)


def test_a_fully_measured_book_keeps_its_point_and_collapses_its_bounds():
    cand, m1 = _pair(3000, 0.5, 8)
    _, m2 = _pair(3000, 0.2, 8)
    rec = g4_correlation_to_book(cand, held_book=[("a", m1, 2.0), ("b", m2, 1.0)])
    assert rec.measured_pairs == 2 and rec.unmeasured_pairs == 0 and rec.reason == ""
    assert rec.unmeasured_weight_share == 0.0
    assert rec.correlation_bounds[0] == pytest.approx(rec.correlation_to_book)
    assert rec.correlation_bounds[1] == pytest.approx(rec.correlation_to_book)


def test_a_member_named_candidate_is_measured_not_collapsed():
    cand, mem = _pair(3000, 0.5, 9)
    rec = g4_correlation_to_book(cand, held_book=[("candidate", mem, 1.0)])
    assert rec.measured_pairs == 1 and rec.correlation_to_book is not None


# --------------------------------------------------------------------------
# the record cannot drop a member
# --------------------------------------------------------------------------

def test_a_record_with_a_member_in_neither_count_is_refused():
    with pytest.raises(JudgeMisuse, match="silently dropped"):
        G4Record(correlation_to_book=0.3, book_size=2, trivially_passed=False,
                 measured_pairs=1, unmeasured_pairs=0)


def test_a_counted_unmeasured_member_must_be_named():
    with pytest.raises(JudgeMisuse, match="named"):
        G4Record(correlation_to_book=None, book_size=1, trivially_passed=False,
                 unmeasured_pairs=1)


def test_the_cold_start_record_still_constructs_and_persists():
    rec = g4_correlation_to_book({}, held_book=())
    out = g4_persisted_fields(rec)
    assert out["g4_book_size"] == 0 and out["g4_trivially_passed"] is True
    assert out["g4_unmeasured_weight_share"] is None and out["g4_correlation_bounds"] is None
    G4Record(correlation_to_book=None, book_size=0, trivially_passed=True)


def test_the_persisted_shape_is_json_and_carries_the_scorecards_columns():
    cand, mem = _pair(3000, 0.5, 10)
    young = {d: mem[d] for d in list(mem)[:20]}
    out = g4_persisted_fields(g4_correlation_to_book(
        cand, held_book=[("a", mem, 1.0), ("y", young, 1.0)]))
    back = json.loads(json.dumps(out))
    for key in ("g4_correlation_to_book", "g4_unmeasured_pairs", "g4_line"):
        assert key in back                     # scorecard_writer columns 30-32
    assert back["g4_unmeasured_members"] == [
        {"name": "y", "cause": "thin_overlap", "shared_dates": 20,
         "joint_observations": None, "weight": 1.0, "detail": ""}]   # detail: CL-409


# --------------------------------------------------------------------------
# the writers, and a census of what they read
# --------------------------------------------------------------------------

G4_FIELDS = {f.name for f in fields(G4Record)}


def g4_attribute_reads(source: str) -> set:
    """Every `<name>.<attr>` read where the name is `g4` or `g4_record` — the
    names the writers bind a G4Record to, so the attributes they take off it
    by hand. HEAD's `calibration_run.py` read `g4.shrunk_pairs` this way."""
    tree = ast.parse(source)
    out = set()
    for node in ast.walk(tree):
        if (isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name)
                and node.value.id in ("g4", "g4_record")):
            out.add(node.attr)
    return out


def test_the_census_flags_a_field_the_record_does_not_have():
    assert g4_attribute_reads("x = g4.shrunk_pairs") - G4_FIELDS == {"shrunk_pairs"}
    assert g4_attribute_reads("x = g4.book_size") - G4_FIELDS == set()


@pytest.mark.parametrize("rel", ["scripts/loop_background.py", "scripts/calibration_run.py",
                                 "adaptive_apex/research/hold_route.py"])
def test_no_writer_reads_a_g4_field_that_does_not_exist(rel):
    src = (REPO / rel).read_text(encoding="utf-8")
    assert g4_attribute_reads(src) - G4_FIELDS == set(), rel


@pytest.mark.parametrize("rel", ["scripts/loop_background.py", "scripts/calibration_run.py",
                                 "adaptive_apex/research/hold_route.py"])
def test_every_writer_persists_g4_through_the_one_shape(rel):
    tree = ast.parse((REPO / rel).read_text(encoding="utf-8"))
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
             and getattr(n.func, "id", None) == "g4_persisted_fields"]
    assert calls, f"{rel} computes g4 and does not persist it through g4_persisted_fields"


def test_the_unmeasured_member_carries_its_weight_and_cause():
    names = {f.name for f in fields(G4Unmeasured)}
    # `detail` added 2026-10-27 by CL-409: the clock reader's reason in words
    assert names == {"name", "cause", "shared_dates", "joint_observations", "weight",
                     "detail"}


def test_it_is_deterministic():
    cand, mem = _pair(3000, 0.5, 11)
    young = {d: mem[d] for d in list(mem)[:20]}
    book = [("a", mem, 1.5), ("y", young, 0.5)]
    a = g4_persisted_fields(g4_correlation_to_book(cand, held_book=book))
    b = g4_persisted_fields(g4_correlation_to_book(cand, held_book=book))
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def test_the_preregistration_is_the_one_its_sha_declares_whatever_the_line_endings():
    """The gate refuses on a moved pre-registration. It hashes LF-normalised
    bytes: a clean checkout wrote CRLF and the raw-byte hash refused a GREEN
    gate in a HEAD worktree (2026-10-26)."""
    import hashlib
    folder = REPO / "artifacts" / "mc_cl396_g4_accounting"
    raw = (folder / "preregistration.md").read_bytes()
    declared = (folder / "prereg_sha1.txt").read_text(encoding="utf-8").split()[0]
    for form in (raw.replace(b"\r\n", b"\n"), raw.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")):
        assert hashlib.sha1(form.replace(b"\r\n", b"\n")).hexdigest() == declared
