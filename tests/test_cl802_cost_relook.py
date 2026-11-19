"""F10 / CL-802 (G23 CP-RELOOK): a cell parked on a cost abstain is re-judged
ONCE when its cost carries a strictly later MEASUREMENT.

The row (vault 05-build/open-items.md, CL-802): *"A cell parked on a cost
abstain is never re-judged when its cost becomes measured."* The ruling is
Hussain's (ledger addendum 379); the eight pins are addendum 381 item 31; the
research is `research/R-CL802-cost-relook.md`.

Two kinds of test. The PURE ones pin `adaptive_apex/research/cost_relook.py`
(the store's grammar and the due rule). The DRIVEN ones run the loop's own
`run_cell_pipeline` to its cost door on a synthetic series, with the cell's
capture held at a chosen value and the toll gate set to refuse, so the cell
stops at the park or just after it and never reaches the screen.

RED plants (fail on HEAD, before the build): a parked cell is re-asked on a
later measurement before the 21-bar floor; the look is spent once; an
inconclusive look gives it back; a relook row carries its KIND and leaves
the allocator arm, the family prior, the tier counts, the stage prior and the
presence recut; the presence recut does not raise on a park (CL-839).
GREEN twins: the same measurement re-read is not a trigger; a cell with no
measured band never parks for a relook; an ordinary row counts as before.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from adaptive_apex.research import cost_relook as cr
from adaptive_apex.research.cost_abstain import MeasuredBand

ROOT = Path(__file__).resolve().parents[1]
LOOP = ROOT / "scripts" / "loop_background.py"

M0, M1, M2 = "2026-10-01", "2026-10-03", "2026-11-20"


# ------------------------------------------------------------ pure module
def _park(sym="AMD.US", iv="1d", eff="trend", date="2026-11-14", m=M0):
    return cr.parked_row(
        instrument=sym, interval=iv, effect=eff, family="ts_momentum",
        cell=f"{sym}|{eff}|{date}", park_data_date=date, edge_bps=100.0,
        band=MeasuredBand(point_bps=100.0, width_bps=2.0), measured_on=m,
        source="venue_measurement", parked_on=date)


def test_plant_a_park_is_open_and_due_on_a_strictly_later_measurement():
    op = cr.open_relooks([_park()])
    e = op[("AMD.US", "1d", "trend")]
    assert e["last_measured_on"] == M0
    assert cr.relook_due(e, M1)


def test_twin_the_same_or_an_older_measurement_is_not_a_trigger():
    e = cr.open_relooks([_park(m=M1)])[("AMD.US", "1d", "trend")]
    assert not cr.relook_due(e, M1)        # a re-read, not new information
    assert not cr.relook_due(e, M0)
    assert not cr.relook_due(e, "")        # no measured band now
    assert not cr.relook_due(None, M2)


def test_plant_a_look_is_spent_once_and_never_twice():
    p = _park()
    e = cr.open_relooks([p])[("AMD.US", "1d", "trend")]
    lk = cr.looked_row(entry=e, cell="k", measured_on=M1, looked_on="d")
    assert cr.open_relooks([p, lk]) == {}


def test_plant_an_inconclusive_look_gives_the_budget_back():
    p = _park()
    e = cr.open_relooks([p])[("AMD.US", "1d", "trend")]
    band = MeasuredBand(point_bps=100.0, width_bps=2.0)
    rows = [p, cr.looked_row(entry=e, cell="k", measured_on=M1, looked_on="d"),
            cr.inconclusive_row(entry=e, cell="k", measured_on=M1,
                                edge_bps=100.0, band=band)]
    e2 = cr.open_relooks(rows)[("AMD.US", "1d", "trend")]
    assert e2["last_measured_on"] == M1
    assert not cr.relook_due(e2, M1)
    assert cr.relook_due(e2, M2)


def test_plant_a_newer_park_supersedes_the_older_one():
    old, new = _park(date="2026-10-01"), _park(date="2026-11-14")
    e = cr.open_relooks([old, new])[("AMD.US", "1d", "trend")]
    assert e["park_data_date"] == "2026-11-14"
    e = cr.open_relooks([new, old])[("AMD.US", "1d", "trend")]
    assert e["park_data_date"] == "2026-11-14"


def test_plant_a_base_asked_since_the_park_is_not_relooked():
    e = cr.open_relooks([_park(date="2026-11-14")])[("AMD.US", "1d", "trend")]
    assert cr.relook_due(e, M1, last_asked_date="2026-11-14")
    assert not cr.relook_due(e, M1, last_asked_date="2026-12-15")


def test_plant_the_key_keeps_the_data_date_last_and_names_itself():
    e = _park(date="2026-11-14")
    k = cr.relook_cell_key("AMD.US|trend", e, M1, "2026-11-20")
    assert k == "AMD.US|trend|relook-2026-11-14~2026-10-03|2026-11-20"
    assert k.rsplit("|", 1)[1] == "2026-11-20"
    assert cr.is_relook_cell(k)
    assert not cr.is_relook_cell("AMD.US|trend|2026-11-20")
    assert not cr.is_relook_cell("AMD.US|trend|@4h|2026-11-20")


def test_twin_a_park_without_its_measurement_is_refused():
    with pytest.raises(ValueError):
        _park(m="")


# ------------------------------------------------------- the readers (pin 7, 8)
_RELOOK_PASS = {"cell": "AMD.US|trend|relook-2026-11-14~2026-10-03|2026-11-20",
                "outcome": "judged: FINAL PASS (x)", "kind": "relook",
                "family": "ts_momentum", "tier": "known_known"}
_PASS = {"cell": "AMD.US|trend|2026-11-14", "outcome": "judged: FINAL PASS (x)",
         "family": "ts_momentum", "tier": "known_known"}


def test_plant_a_relook_pass_never_reaches_the_allocator_arm():
    from adaptive_apex.research import hunt_allocation as ha
    f = ha.fold_arms([_PASS, _RELOOK_PASS])
    (arm,) = f
    assert (f[arm]["looks"], f[arm]["finds"]) == (1, 1)
    assert (f[arm]["relook_looks"], f[arm]["relook_finds"]) == (1, 1)


def test_twin_ordinary_rows_fold_exactly_as_before():
    from adaptive_apex.research import hunt_allocation as ha
    f = ha.fold_arms([_PASS])
    (arm,) = f
    assert f[arm] == {"looks": 1, "finds": 1, "refused": 0}


def test_plant_a_relook_never_counts_in_the_family_prior_or_the_tiers():
    from adaptive_apex.research import creation_feedback as cf
    from adaptive_apex.research import spawn_priors as sp
    assert sp._charged(_PASS) and not sp._charged(_RELOOK_PASS)
    s1, v1, _ = cf.tier_counts([_PASS])
    s2, v2, _ = cf.tier_counts([_PASS, _RELOOK_PASS])
    assert (s1, v1) == (s2, v2)


def test_plant_a_relook_is_not_a_second_stage_observation():
    from adaptive_apex.research import cell_prediction as cp
    a = cp.Predictor.fit([_PASS], [])
    b = cp.Predictor.fit([_PASS, _RELOOK_PASS], [])
    assert a.stage.n_rows == 1
    assert (a.stage.key_counts, a.stage.n_rows) == (
        b.stage.key_counts, b.stage.n_rows)


def _cut(recs):
    """A recut's counts, without the snapshot hash (the file's bytes)."""
    return [(r.family, r.instrument, r.n_hits, r.n_attempts, r.n_passes)
            for r in recs]


def _write_rows(p, rows):
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def test_plant_cl839_the_presence_recut_does_not_raise_on_a_park(tmp_path):
    from adaptive_apex.prospecting import presence_seeding as ps
    p = tmp_path / "bg_progress.jsonl"
    park = {"cell": "AMD.US|trend|2026-11-14",
            "outcome": "cost abstain (R6 NOT SURE): 100.0bps/trip is INSIDE "
                       "the cost band [98.0, 102.0]bps (venue_measurement) "
                       "— parked, trial COUNTS"}
    screen = {"cell": "AMD.US|trend|2026-11-15", "outcome": "judged: x"}
    _write_rows(p, [park, screen])
    recs = ps.recut_from_bg_progress(p, recut_on="2026-11-18")
    _write_rows(p, [screen])
    assert _cut(recs) == _cut(ps.recut_from_bg_progress(p, recut_on="2026-11-18"))


def test_plant_a_relook_row_is_not_a_second_presence_attempt(tmp_path):
    from adaptive_apex.prospecting import presence_seeding as ps
    p = tmp_path / "bg_progress.jsonl"
    _write_rows(p, [_PASS])
    a = ps.recut_from_bg_progress(p, recut_on="2026-11-18")
    _write_rows(p, [_PASS, _RELOOK_PASS])
    assert _cut(a) == _cut(ps.recut_from_bg_progress(p, recut_on="2026-11-18"))


def test_twin_the_presence_recut_still_refuses_an_unknown_outcome(tmp_path):
    from adaptive_apex.prospecting import presence_seeding as ps
    p = tmp_path / "bg_progress.jsonl"
    _write_rows(p, [{"cell": "AMD.US|trend|d", "outcome": "something new"}])
    with pytest.raises(ps.SeedingMisuse):
        ps.recut_from_bg_progress(p, recut_on="2026-11-18")


# ----------------------------------------------------- the loop, driven
def _loop():
    spec = importlib.util.spec_from_file_location("_lb_cl802", LOOP)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _series(n=900, start="2023-01-02"):
    import datetime as dt
    d0 = dt.date.fromisoformat(start)
    out, px = [], 100.0
    for i in range(n):
        px *= 1.0 + (0.004 if (i // 17) % 2 else -0.003)
        out.append(((d0 + dt.timedelta(days=i)).isoformat(), px))
    return out


class _Drive:
    """`run_cell_pipeline` on ONE family, stopped at the cost door: the
    capture is held at `edge_bps`, and the toll gate refuses everything
    (a toll multiple no capture can clear), so no cell reaches the screen."""

    def __init__(self, tmp_path, monkeypatch, edge_bps):
        m = _loop()
        self.m = m
        state = tmp_path / "loop_state"
        state.mkdir()
        monkeypatch.setattr(m, "STATE", state)
        monkeypatch.setattr(m, "PROGRESS", state / "bg_progress.jsonl")
        monkeypatch.setattr(m, "RESERVATIONS", tmp_path / "res.jsonl")
        monkeypatch.setattr(m, "EFFECTS", (("trend", "ts_momentum"),))
        monkeypatch.setattr(m, "f04_gate", lambda **k: None)
        monkeypatch.setattr(m, "window_bars_for", lambda **k: 1)
        # F198 / CL-37 (2026-11-19, session A1): the cell must TRADE to reach
        # the cost door. On `_series` the real ts_momentum candidate opens once
        # and never closes (0 completed round trips), which the loop's old
        # FLIPS unit read as turnover and F198's unit refuses ex ante. The
        # harness stubs the rule to one that completes trips, as it stubs the
        # window and the capture; nothing it asserts changes.
        _rs = m.rs
        monkeypatch.setitem(_rs.SINGLE, "ts_momentum",
                            lambda view, i, params, pos: 1 if (i // 10) % 2 else 0)
        monkeypatch.setattr(m, "_PRED_SEAM", None)
        monkeypatch.setattr(m, "_RELOOK", None, raising=False)
        monkeypatch.setattr(m, "log", lambda *a, **k: None)
        from adaptive_apex.research import fold_refit
        monkeypatch.setattr(fold_refit, "capture_per_trip",
                            lambda *a, **k: edge_bps / 1e4)
        self.marks = []
        real_mark = m.mark

        def _mark(cell, outcome, **k):
            self.marks.append((cell, outcome))
            real_mark(cell, outcome, **k)
        monkeypatch.setattr(m, "mark", _mark)
        self.done = set()

    def ctx(self, *, series, measured_on, band=True):
        m = self.m
        s = series
        return m.InstrumentCell(
            sym="AMD.US", hunt_iv="1d", series=s,
            labels={d: "calm" for d, _ in s}, data_date=s[-1][0],
            cell_run_on=s[-1][0], cost=0.0100, cost_source="venue_measurement",
            cost_basis="test", screening_note="",
            cost_band=(MeasuredBand(point_bps=100.0, width_bps=2.0)
                       if band else None),
            cost_measured_on=measured_on if band else "")

    def run(self, ctx, run_on):
        self.marks.clear()
        self.m.run_cell_pipeline(
            ctx, args=SimpleNamespace(continuous=True), run_on=run_on,
            done=self.done, pool_ids=set(), n_next=0, cells_run=0,
            reask_floor=21, toll_multiple=1e9, max_trips_yr=None,
            _bucket_of={}, _quota_pending=set(), _quota_spent=[],
            _run_by_arm={}, _cap_by_arm={}, _deferred_by_arm={})
        for c, _ in self.marks:
            self.done.add(c)
        return list(self.marks)

    def store(self):
        p = self.m.STATE / cr.RELOOK_BASENAME
        return ([json.loads(l) for l in p.read_text(encoding="utf-8").splitlines()]
                if p.exists() else [])

    def progress(self):
        return [json.loads(l) for l in
                self.m.PROGRESS.read_text(encoding="utf-8").splitlines()]


def test_plant_a_parked_cell_is_relooked_once_on_a_later_measurement(
        tmp_path, monkeypatch):
    dr = _Drive(tmp_path, monkeypatch, edge_bps=100.0)    # inside [98, 102]
    s = _series()
    got = dr.run(dr.ctx(series=s, measured_on=M0), "2026-11-18")
    assert len(got) == 1 and got[0][1].startswith("cost abstain (R6 NOT SURE)")
    assert [r["kind"] for r in dr.store()] == [cr.PARKED]
    # same data, same measurement: the ordinary re-ask gate holds it
    assert dr.run(dr.ctx(series=s, measured_on=M0), "2026-11-19") == []
    # a cost measured LATER, the data not moved: one relook, the band now
    # puts the edge BELOW its best case, so it resolves (FAILS the cost door
    # and the toll gate refuses) and the look is spent
    dr2 = MeasuredBand(point_bps=140.0, width_bps=2.0)
    ctx = dr.ctx(series=s, measured_on=M1)._replace(cost_band=dr2)
    got = dr.run(ctx, "2026-11-20")
    assert len(got) == 1 and "|relook-" in got[0][0]
    assert got[0][1].startswith("toll gate")
    assert got[0][0].rsplit("|", 1)[1] == s[-1][0]
    assert [r["kind"] for r in dr.store()] == [cr.PARKED, cr.LOOKED]
    assert dr.progress()[-1]["kind"] == cr.PROGRESS_KIND
    # pin 1: never twice, whatever is measured next
    ctx = dr.ctx(series=s, measured_on=M2)._replace(cost_band=dr2)
    assert dr.run(ctx, "2026-11-21") == []


def test_plant_an_inconclusive_relook_keeps_the_cell_parked(
        tmp_path, monkeypatch):
    dr = _Drive(tmp_path, monkeypatch, edge_bps=100.0)
    s = _series()
    dr.run(dr.ctx(series=s, measured_on=M0), "2026-11-18")
    got = dr.run(dr.ctx(series=s, measured_on=M1), "2026-11-20")
    assert len(got) == 1 and "|relook-" in got[0][0]
    assert got[0][1].startswith("cost abstain (R6 NOT SURE)")
    assert [r["kind"] for r in dr.store()] == [
        cr.PARKED, cr.LOOKED, cr.INCONCLUSIVE]
    # pin 2: the budget is intact; the next LATER measurement looks again
    got = dr.run(dr.ctx(series=s, measured_on=M2), "2026-11-22")
    assert len(got) == 1 and "|relook-" in got[0][0]


def test_plant_a_relook_never_moves_the_base_re_ask_cadence(
        tmp_path, monkeypatch):
    dr = _Drive(tmp_path, monkeypatch, edge_bps=100.0)
    s = _series()
    dr.run(dr.ctx(series=s, measured_on=M0), "2026-11-18")
    dr.run(dr.ctx(series=s, measured_on=M1), "2026-11-20")     # inconclusive
    # 21 new bars after the PARK's date: the ordinary re-ask runs
    s2 = _series(n=len(s) + 21)
    got = dr.run(dr.ctx(series=s2, measured_on=M1), "2026-12-12")
    assert len(got) == 1 and "|relook-" not in got[0][0]
    assert got[0][0].endswith("|" + s2[-1][0])


def test_twin_no_measured_band_no_park_record_and_no_relook(
        tmp_path, monkeypatch):
    dr = _Drive(tmp_path, monkeypatch, edge_bps=100.0)
    s = _series()
    got = dr.run(dr.ctx(series=s, measured_on=M0, band=False), "2026-11-18")
    assert len(got) == 1 and got[0][1].startswith("toll gate")
    assert dr.store() == []
    assert "kind" not in dr.progress()[-1]
