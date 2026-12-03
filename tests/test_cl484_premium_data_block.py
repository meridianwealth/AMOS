"""CL-484 (F29 `RESTATED-CACHES`): a judged row the PREMIUM STAGE writes names
the bytes it was judged on, as the timing judge's rows have since F29 — and
the reader names any judge that writes a judged row without them.

The two PLANTS (RED on HEAD e47be699 before the fix, run in a throwaway
worktree; recorded in the addendum) and their GREEN twins (the same path,
healthy, green before and after):

  * plant: a single-name hold row the stage writes carries `data` whose
    consumed digest is the series' own; twin: the same row still carries its
    `route` and its hold-selection fields (the F15 / CL-481 rows this fold
    does not touch).
  * plant: `restated_trials.writer_gaps` names a post-F29 row with no block;
    twin: `restated_trials.read_verdicts` still reads such a row UNRECORDED.

The judge itself (`hold_route.judge_hold`, ~5 s of bootstrap a row) is
stubbed here to a fixed verdict: these tests pin the RECORD, not the doors.
The gate `scripts/mc_cl484_premium_data_block.py` runs the real judge.
"""
from __future__ import annotations

import json
import math
import pathlib
import sys

import pytest

from adaptive_apex.data_vendors import market_data as md
from adaptive_apex.research import creation_route
from adaptive_apex.research import hold_route as hr
from adaptive_apex.research import premium_stage as ps
from adaptive_apex.series import fingerprint as fp

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
import restated_trials as rt  # noqa: E402

LOOP_SRC = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")


def _series(n=400, drift=0.004, base=100.0, y0=2010):
    out, v = [], base
    for k in range(n):
        v *= math.exp(drift + (0.01 if k % 2 else -0.01))
        out.append((f"{y0 + k // 200}-{1 + (k % 200) // 28:02d}-{1 + (k % 200) % 28:02d}",
                    float(f"{v:.6f}")))
    return out


def _text(rows):
    return "date,value\n" + "\n".join(f"{d},{v:.6f}" for d, v in rows) + "\n"


def _fake_judge(dev, held, **kw):
    return {"judgement": "PASS", "g2_creation_score": 1.0, "final_pass": True,
            "judgement_reason": "stub"}


@pytest.fixture
def cache(tmp_path, monkeypatch):
    c = tmp_path / "cache"
    monkeypatch.setattr(md, "CACHE", c)
    monkeypatch.setattr(md, "VINTAGES", c / "vintages", raising=False)
    monkeypatch.setattr(md, "_TOUCHED", {}, raising=False)
    monkeypatch.setattr(hr, "judge_hold", _fake_judge)
    return c


def _stage(tmp_path, tag="s"):
    d = tmp_path / tag
    d.mkdir(parents=True, exist_ok=True)
    return ps.PremiumStage(pool_path=d / "pool.jsonl", passes_path=d / "passes.jsonl",
                           failures_path=d / "failures.jsonl",
                           bucket_record=d / "bucket.jsonl", run_on="2026-11-03",
                           seed=1, bucket_of={}, log=lambda *_: None,
                           asset_class_of=lambda s: hr.EQUITY)


def _publish(sym, rows):
    p = md.cache_path(sym, "1d")
    md._publish(p, _text(rows), {"symbol": sym, "fetched_on": "2026-10-29",
                                 "observed_at": "2026-10-29T06:00:00+00:00",
                                 "vendor": "EODHD", "bars": len(rows),
                                 "first": rows[0][0], "last": rows[-1][0]})
    return p


def _observe(stage, sym, rows, **kw):
    kwargs = dict(sym=sym, interval="1d", series=rows,
                  labels={d for d, _ in rows}, cost=0.002)
    kwargs.update(kw)
    return stage.observe(**kwargs)


def _rows(path):
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def _judged(stage, sym):
    return next(r for p in (stage.passes, stage.failures) for r in _rows(p)
                if r.get("instrument") == sym)


# --------------------------------------------------------------------------
# PLANT 1 and its twin — the row
# --------------------------------------------------------------------------
def test_plant_a_judged_hold_row_names_the_series_it_was_judged_on(cache, tmp_path):
    rows = _series()
    _publish("A.US", rows)
    st = _stage(tmp_path)
    _observe(st, "A.US", rows)                 # no source: HEAD's call shape
    row = _judged(st, "A.US")
    assert row["data"]["consumed"]["digest"] == fp.fingerprint_rows(rows).digest


def test_twin_the_hold_row_still_carries_its_route_and_selection(cache, tmp_path):
    rows = _series()
    _publish("A.US", rows)
    st = _stage(tmp_path)
    _observe(st, "A.US", rows)
    row = _judged(st, "A.US")
    assert row["route"] == creation_route.HOLD_PREMIUM
    assert any(k.startswith("hold_selection") for k in row)


# --------------------------------------------------------------------------
# PLANT 2 and its twin — the reader
# --------------------------------------------------------------------------
def test_plant_the_reader_names_a_post_f29_judge_without_a_block():
    rows = [{"route": "hold-premium", "run_on": "2026-10-29"},
            {"route": "hold-premium", "run_on": "2026-10-29", "data": {}},
            {"run_on": "2026-10-30"},
            {"route": "hold-premium", "run_on": "2026-10-01"}]
    assert rt.writer_gaps(rows) == {"hold-premium": 1, "creation": 1}


def test_twin_the_reader_still_reads_a_blockless_row_unrecorded(tmp_path):
    p = tmp_path / "passes.jsonl"
    p.write_text(json.dumps({"strategy_id": "HOLD-X.US-1d", "run_on": "2026-10-29"}) + "\n",
                 encoding="utf-8")
    v = rt.read_verdicts(str(p), str(tmp_path / "none.jsonl"), str(tmp_path))
    assert [x["verdict"] for x in v] == ["UNRECORDED"]


# --------------------------------------------------------------------------
# The contract
# --------------------------------------------------------------------------
def test_the_source_is_the_served_sidecars_digest(cache, tmp_path):
    rows = _series()
    p = _publish("A.US", rows)
    st = _stage(tmp_path)
    _observe(st, "A.US", rows, source=md.source_identity("A.US", "1d"))
    src = _judged(st, "A.US")["data"]["source"]
    assert src["digest"] == md.read_sidecar(p)[fp.SIDECAR_DIGEST]
    assert src["file"] == p.name


def test_no_source_is_recorded_as_such_never_as_an_empty_identity(cache, tmp_path):
    rows = _series()
    st = _stage(tmp_path)
    _observe(st, "A.US", rows, source=None)
    src = _judged(st, "A.US")["data"]["source"]
    assert src["digest"] is None and src["why"]


def test_both_registrations_name_the_digest_before_the_look(cache, tmp_path):
    from adaptive_apex.research.trial_registry import read
    rows = _series()
    st = _stage(tmp_path)
    _observe(st, "A.US", rows)
    want = fp.fingerprint_rows(rows).digest
    pool = {t.trial_id: t for t in read(st.pool)}
    assert want in pool["HOLD-SCREEN-A.US-1d"].basis
    assert want in pool[hr.trial_id("A.US", "1d")].basis


def test_a_bucket_nomination_carries_its_own_members_block(cache, tmp_path):
    st = _stage(tmp_path)
    series = {s: _series(base=b) for s, b in (("A.US", 50.0), ("B.US", 80.0), ("C.US", 120.0))}
    for s, rows in series.items():
        st._ids.add(f"HOLD-SCREEN-{s}-1d")      # screened already: no row from observe
        _observe(st, s, rows)
    dev, held = st._split(st._dated["A.US"])
    st._nominate_and_judge(sym="A.US", members=("A.US",), dev=[r for _, r in dev],
                           held=[r for _, r in held], held_dates=[d for d, _ in held],
                           route=creation_route.BUCKET_VERDICT, dev_psr=1.0,
                           basis="probe", cost=0.002)
    assert (_judged(st, "A.US")["data"]["consumed"]["digest"]
            == fp.fingerprint_rows(series["A.US"]).digest)


def test_a_basket_row_carries_every_members_block(cache, tmp_path):
    st = _stage(tmp_path)
    members = ("A.US", "B.US", "C.US")
    for i, s in enumerate(members):
        st._ids.add(f"HOLD-SCREEN-{s}-1d")
        _observe(st, s, _series(base=50.0 + 30 * i))
    st._nominate_and_judge(sym="BASKET:b:equity", members=members, dev=[0.001] * 300,
                           held=[0.001] * 100, held_dates=[f"2012-01-{k:02d}" for k in range(1, 101)],
                           route=creation_route.BUCKET_VERDICT, dev_psr=1.0,
                           basis="probe", cost=0.002, bucket="b")
    rec = [r for r in _rows(st.bucket_record) if r.get("kind") == "basket_judged"][0]
    assert sorted(rec["data_members"]) == list(members)
    assert all(b["consumed"]["digest"] for b in rec["data_members"].values())
    # ~~assert not _rows(st.passes) and not _rows(st.failures)   # a basket has no paper route~~
    # F115 / CL-401 (R-CL401-1, RULED, addendum 1588): a basket's FINAL PASS enters the pass
    # ledger with its members as `instruments`, carrying every member's block; never failures.
    assert not _rows(st.failures)
    for row in _rows(st.passes):
        assert row["instruments"] == list(members) and sorted(row["data_members"]) == list(members)
    assert len(_rows(st.passes)) == int(bool(rec["final_pass"]))


def test_a_direct_caller_that_never_observed_gets_a_block_that_says_why(tmp_path):
    st = _stage(tmp_path)
    blk = st._block_for("NEVER.US")
    assert blk["consumed"] is None and "not observed" in blk["source"]["why"]


def test_the_decision_is_untouched_by_the_block(cache, tmp_path):
    rows = _series()
    _publish("A.US", rows)
    a, b = _stage(tmp_path, "a"), _stage(tmp_path, "b")
    _observe(a, "A.US", rows, source=md.source_identity("A.US", "1d"))
    _observe(b, "A.US", rows, source=None)
    strip = lambda r: {k: v for k, v in r.items() if k != "data"}
    assert strip(_judged(a, "A.US")) == strip(_judged(b, "A.US"))


def test_the_row_anchors_judged_for_the_tester(cache, tmp_path):
    from adaptive_apex.testing import holder_restatement as hrs
    rows = _series()
    p = _publish("A.US", rows)
    st = _stage(tmp_path)
    _observe(st, "A.US", rows, source=md.source_identity("A.US", "1d"))
    row = _judged(st, "A.US")
    anc = hrs.anchor_for(row, md.read_vintages(p), vendor="EODHD", file=p.name,
                         judged_on=rows[-1][0], run_on="2099-12-31")
    assert anc["basis"] == "JUDGED" and anc["record"] is not None


def test_a_restatement_of_a_hold_rows_series_reads_restated(cache, tmp_path):
    rows = _series()
    p = _publish("A.US", rows)
    st = _stage(tmp_path)
    _observe(st, "A.US", rows, source=md.source_identity("A.US", "1d"))
    row = _judged(st, "A.US")
    new = [(d, v * 0.97) if k < 300 else (d, v) for k, (d, v) in enumerate(rows)]
    md._publish(p, _text(new), {"symbol": "A.US", "fetched_on": "2026-11-02",
                                "observed_at": "2026-11-02T06:00:00+00:00",
                                "vendor": "EODHD", "bars": len(new),
                                "first": new[0][0], "last": new[-1][0]})
    old = md.vintage_record(p, row["data"]["source"]["digest"])
    assert fp.verdict_for_row(row, _text(new), old_vintage=old)["verdict"] == "RESTATED"


def test_the_loop_hands_the_served_source_to_observe():
    i = LOOP_SRC.index("_PREMIUM.observe(")
    call = LOOP_SRC[i:LOOP_SRC.index(")", LOOP_SRC.index("_SOURCE_READINGS.get(", i)) + 2]
    assert "source=_SOURCE_READINGS.get(" in call
    assert "(cell_ctx.sym, cell_ctx.hunt_iv)" in call


def test_the_summary_carries_writer_gaps_with_its_basis(tmp_path):
    p = tmp_path / "f.jsonl"
    p.write_text(json.dumps({"route": "hold-premium", "run_on": "2026-10-29"}) + "\n",
                 encoding="utf-8")
    s = rt.summary(rt.read_verdicts(str(tmp_path / "none.jsonl"), str(p), str(tmp_path)))
    assert s["writer_gaps"] == {"hold-premium": 1}
    assert rt.F29_FROM in s["writer_gaps_basis"]
