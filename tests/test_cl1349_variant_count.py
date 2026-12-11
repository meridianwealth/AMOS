"""F03 / CL-1349 — the MinBTL variant cap counts a variant when it is TRIED.

CL-41 (ii), as ruled (addendum 665), caps the variants TRIED on an instrument;
`required_depth.variants_spent`'s docstring defines the count as one per
distinct (symbol, effect, interval) that reached a trial outcome. Until this
build, `creation_gate._gate_cell` added a cell to the sweep context's `spent`
the moment it PASSED the gate, before any look: a cell the loop then deferred
(arm cap, tier share) or marked non-trial (no completed round trip, infeasible
window) still raised its instrument's count for the rest of the run date, and
siblings parked VARIANT_CAP on a count the store never holds (measured by A2,
audit depth R02: 84,281 of 238,210 variant_cap park rows were false parks).

The plants (RED on the pre-build tree) and their twins (GREEN on both):
  * passing the gate counts nothing; a trial outcome written by the loop's one
    progress writer counts once; a non-trial outcome counts nothing;
  * the cap read at a cell is the LIVE count, so a trial earlier in the same
    pass is seen by its sibling (the pre-build tree read the instrument's
    count frozen at gate_instrument time and over-admitted);
  * the in-memory count and the next day's rebuild from the store agree;
  * 'screen refused before the look' is not a trial (the loop's own comment).
"""
from __future__ import annotations

import importlib.util
import json
import os
import pathlib

from adaptive_apex.research import creation_gate as cg
from adaptive_apex.research import data_gaps as gaps
from adaptive_apex.research import gate_authority as ga
from adaptive_apex.research import required_depth as rdp

REPO = pathlib.Path(__file__).resolve().parents[1]
SPAN = 6.0                      # rdp.assess(span=6.0) caps at 17 variants
SYM = "TEST.CC"


def _cap() -> int:
    return rdp.assess(span=SPAN, spent=0).cap


def _ctx(tmp_path, run_on="2026-12-11", spent=0, tried=()):
    root = str(tmp_path)
    ctx = cg.SweepContext(
        run_on=run_on, root=root, registry=ga.load(str(REPO)), policy=None,
        records={}, register={}, spent={SYM: spent} if spent else {},
        tried=set(tried),
        ledger=gaps.Ledger(os.path.join(root, "parks.jsonl")), failures=[])
    cg._CTX.clear()
    cg._CTX[cg._key(run_on, root)] = ctx
    return ctx


def _gate(spent):
    """The instrument gate as `_gate_instrument` builds it: depth read once,
    at the count the context held then."""
    return cg.InstrumentGate(series=[], decision=None, screening=None,
                             refusal=None, depth=rdp.assess(span=SPAN, spent=spent),
                             fields=("close",))


def _cell(ctx, gate, effect):
    return cg._gate_cell(run_on=ctx.run_on, gate=gate, cell=f"{SYM}|{effect}",
                         symbol=SYM, effect=effect, family="ma_cross",
                         interval="1d", root=ctx.root)


# ------------------------------------------------------------------ plants

def test_plant_passing_the_gate_counts_no_variant(tmp_path):
    """RED before CL-1349: a pass raised `spent` before any trial."""
    ctx = _ctx(tmp_path, spent=_cap() - 1)
    assert _cell(ctx, _gate(ctx.spent[SYM]), "a") is None
    assert ctx.spent[SYM] == _cap() - 1


def test_plant_a_deferred_cell_does_not_park_its_sibling_next_pass(tmp_path):
    """RED before CL-1349 — A2's fixture: cap 17, 16 truly tried. Cell A passes
    and is deferred (no mark). On the next pass the instrument is re-gated
    from the context's count and sibling B must still be admitted."""
    ctx = _ctx(tmp_path, spent=_cap() - 1)
    assert _cell(ctx, _gate(ctx.spent[SYM]), "a") is None
    regated = _gate(ctx.spent.get(SYM, 0))        # creation_gate line 277's read
    assert _cell(ctx, regated, "b") is None


def test_plant_a_trial_outcome_counts_once_and_a_non_trial_none(tmp_path):
    """RED before CL-1349: no door existed for the loop's writer to count by."""
    ctx = _ctx(tmp_path)
    assert cg.note_outcome(f"{SYM}|a", "judged: PASSED FINAL PASS") is True
    assert cg.note_outcome(f"{SYM}|a|2026-12-11", "toll gate: refused") is False
    for i, out in enumerate((
            "infeasible window ex ante",
            "no completed round trip in the development span: no pilot window "
            "can count one (F198)",
            "screen refused before the look: FAIL",
            "seeded: legacy cell credited at this data date, not re-asked",
            "gate: 10 bars < 504")):
        assert cg.note_outcome(f"{SYM}|n{i}", out) is False
    assert ctx.spent[SYM] == 1
    assert (SYM, "a", "1d") in ctx.tried


def test_plant_a_trial_in_this_pass_is_seen_by_its_sibling(tmp_path):
    """RED before CL-1349: the cell read the count frozen at instrument-gate
    time, so with one variant left two siblings were both admitted."""
    ctx = _ctx(tmp_path, spent=_cap() - 1)
    gate = _gate(ctx.spent[SYM])                  # one gate for the whole pass
    assert _cell(ctx, gate, "a") is None
    cg.note_outcome(f"{SYM}|a", "judged: FAILED")
    parked = _cell(ctx, gate, "b")
    assert parked and parked.startswith("parked: variant_cap")
    assert f"{_cap()} variants spent" in parked


def test_plant_screen_refused_before_the_look_is_not_a_trial():
    """RED before CL-1349: the prefix 'screen' matched it."""
    assert not rdp.is_trial("screen refused before the look: FAIL")
    assert rdp.is_trial("screen: no")
    prog = [{"cell": "A|x", "outcome": "screen refused before the look: FAIL"},
            {"cell": "A|y", "outcome": "judged"}]
    assert rdp.variants_spent(prog)["A"] == 1


def test_plant_mark_is_where_a_trial_is_counted(tmp_path, monkeypatch):
    """RED before CL-1349: the loop's one progress writer counted nothing."""
    p = REPO / "scripts" / "loop_background.py"
    spec = importlib.util.spec_from_file_location("loop_background_cl1349", p)
    bg = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bg)
    monkeypatch.setattr(bg, "STATE", tmp_path)
    monkeypatch.setattr(bg, "PROGRESS", tmp_path / "bg_progress.jsonl")
    monkeypatch.setattr(bg, "_PRED_SEAM", None)
    ctx = _ctx(tmp_path)
    bg.mark(f"{SYM}|a", "judged: FAILED", family="ma_cross")
    bg.mark(f"{SYM}|b", "infeasible window ex ante", family="ma_cross")
    assert ctx.spent.get(SYM) == 1


# ------------------------------------------------------------------- twins

def test_twin_a_tried_cell_parks_its_sibling_at_the_cap(tmp_path):
    """GREEN both sides: A truly tried, so B is the variant over the cap."""
    ctx = _ctx(tmp_path, spent=_cap() - 1)
    assert _cell(ctx, _gate(ctx.spent[SYM]), "a") is None
    ctx.tried.add((SYM, "a", "1d"))
    ctx.spent[SYM] = _cap()                       # A's trial, however counted
    parked = _cell(ctx, _gate(ctx.spent[SYM]), "b")
    assert parked and parked.startswith("parked: variant_cap")


def test_twin_a_reask_of_a_tried_cell_never_parks(tmp_path):
    ctx = _ctx(tmp_path, spent=_cap() + 5, tried={(SYM, "a", "1d")})
    assert _cell(ctx, _gate(ctx.spent[SYM]), "a") is None


def test_twin_a_cell_under_the_cap_is_admitted(tmp_path):
    ctx = _ctx(tmp_path, spent=3)
    assert _cell(ctx, _gate(3), "a") is None


def test_plant_the_live_count_and_the_store_rebuild_agree(tmp_path, monkeypatch):
    """The two owners of one count: the context's in-memory `spent` after the
    loop's marks, and the next run date's rebuild from bg_progress.jsonl."""
    state = tmp_path / "data" / "loop_state"
    state.mkdir(parents=True)
    rows = [(f"{SYM}|a", "judged: FAILED"), (f"{SYM}|b|@1h", "toll gate: no"),
            (f"{SYM}|c", "infeasible window ex ante"),
            (f"{SYM}|d", "screen refused before the look: FAIL"),
            (f"{SYM}|a|2026-12-11", "judged: FAILED")]
    ctx = _ctx(tmp_path)
    for cell, out in rows:
        cg.note_outcome(cell, out)
    with open(state / "bg_progress.jsonl", "w", encoding="utf-8") as fh:
        for cell, out in rows:
            fh.write(json.dumps({"cell": cell, "outcome": out}) + "\n")
    live = dict(ctx.spent)
    cg._CTX.clear()
    reg = ga.load(str(REPO))
    monkeypatch.setattr(cg.ga, "load", lambda root: reg)
    rebuilt = cg.context("2026-12-12", str(tmp_path))
    try:
        assert rebuilt.spent == live == {SYM: 2}
    finally:
        cg._CTX.clear()


def test_plant_note_outcome_with_no_context_never_raises():
    cg._CTX.clear()
    assert cg.note_outcome("X|y", "judged") is False
    assert cg.note_outcome("", "") is False
