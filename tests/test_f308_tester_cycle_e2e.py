"""F308 / CL-1323: one tester cycle run through its REAL stages on a planted estate.

THE GAP (research/R-F308-engine-oracles.md, Gap). Every test that drove
`scripts/loop_tester.py` stubbed its stations (`tests/tester_cycle_stubs.py`,
F214 / CL-831) or stubbed `one_cycle` itself (`tests/test_activity_stamps.py`
calls `main` over a fake cycle). The T1 station's `main` was driven alone
(`tests/test_cl984_c1_adjusted_default.py`), and `forward_intake.sync` alone,
but never one after the other, so a fault in the SEAM between them, a store
the station writes and the next stage never reads, was found only by the live
loop. *(The row's own words, "the creation and tester loops' main is called by
no test", are corrected in the note's Route: `main` is called, over a stubbed
cycle; what no test did is run the stages together.)*

WHAT THIS DOES. The real `one_cycle`, the real `run_stations` (its subprocess
replaced by an in-process call of the real `scripts/t1_paper_run.py` `main`),
then the real `forward_learning`, whose `forward_intake.sync` reads what T1
just wrote. Every other station is the shared stub set. EACH MODULE'S OWN
PATH CONSTANTS are re-rooted at the same relative paths under a temp estate,
so the test cannot plant the seam it checks: if the writer and the reader
name different relative paths, the chain breaks here. T0 and T2 are not run
(they need a parity record and a venue status this estate does not plant);
the cycle row says so in their tails.

WHAT IT DOES NOT COVER, said rather than implied: the CREATION loop
(`scripts/loop_background.py`, 6,600 lines, one `main`) is not run end to end
here; that half of the row is carried as a leftover in the note.
"""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys

from tests import engine_oracles as EO
from tests import tester_cycle_stubs as stubs

#: admission bar of this planted estate. The cycle days: twelve, eight bars
#: apart, from 30 bars after admission. Both chosen from the stages' own floors,
#: met on the first runs of this test: T1 scores a period only past 20 bars
#: (`paper_running_score`'s floor, a declared absence below it), and the intake
#: emits a leg only once it has 10 scored periods (`forward_intake`'s deferral).
#: Fewer would leave the seam vacuous: the intake would defer, never emit.
ADMIT_AT = 500
CYCLE_BARS = tuple(ADMIT_AT + 30 + 8 * k for k in range(12))


def _reroot(monkeypatch, mod, root: pathlib.Path, moved: dict) -> dict:
    """Every Path constant of `mod` under its REPO, re-pointed at the same
    relative path under `root` (or at `moved[name]`, a plant). Returns the
    original paths, so the test can prove none of them was touched."""
    repo = pathlib.Path(mod.REPO)
    originals = {}
    for name, val in list(vars(mod).items()):
        if not name.isupper() or not isinstance(val, pathlib.Path):
            continue
        try:
            rel = val.relative_to(repo)
        except ValueError:
            continue
        originals[name] = val
        monkeypatch.setattr(mod, name, root / moved.get(name, rel))
    return originals


def _stat(p: pathlib.Path):
    return (p.stat().st_size, p.stat().st_mtime_ns) if p.exists() else None


def _cycle(tmp_path, monkeypatch, moved=None):
    import scripts.loop_tester as lt_real
    import scripts.t1_paper_run as t1r
    real_learning = lt_real.forward_learning
    lt = stubs.stub_cycle(
        monkeypatch, progress=lambda r: None,
        make=lambda n: real_learning if n == "forward_learning" else None,
        run=lambda argv, **kw: _station(argv, t1r))
    originals = {**{("lt", k): v for k, v in _reroot(monkeypatch, lt, tmp_path, {}).items()},
                 **{("t1", k): v for k, v in _reroot(monkeypatch, t1r, tmp_path, moved or {}).items()}}
    before = {k: _stat(v) for k, v in originals.items()}
    monkeypatch.setattr(lt, "_TIMING_CLOCK", None)
    monkeypatch.setattr(lt, "_CYCLE_NOW", None)
    _plant_t1(tmp_path, monkeypatch, t1r)
    s = EO.series()["A"]
    reports = []
    for k in CYCLE_BARS:
        on = s[k][0]
        row = lt.one_cycle(on)
        reports.append(row["forward_learning"].get("intake") or {})
    row["intake_reports"] = reports
    after = {k: _stat(v) for k, v in originals.items()}
    touched = sorted(f"{m}.{k}" for (m, k) in originals if before[(m, k)] != after[(m, k)])
    intake = lt.FORWARD_INTAKE
    rows = [json.loads(l) for l in intake.read_text(encoding="utf-8").splitlines()
            if l.strip()] if intake.exists() else []
    return row, rows, touched, t1r


def _station(argv, t1r):
    """`run_stations`' subprocess, in process: the real T1 `main`, the rest not run."""
    script = pathlib.Path(argv[1]).name
    if script != "t1_paper_run.py":
        return subprocess.CompletedProcess(argv, 0, f"{script}: not run on this planted estate", "")
    saved = sys.argv
    sys.argv = ["t1_paper_run.py", "--fetched-on", argv[3]]
    try:
        t1r.main()
    finally:
        sys.argv = saved
    return subprocess.CompletedProcess(argv, 0, "t1 ran in process", "")


def _plant_t1(root, monkeypatch, t1r):
    """One breakout strategy admitted at the fixture's bar ADMIT_AT, its
    series the engine fixture's A."""
    from tests.test_cl482_forward_trusted_prefix import _plant
    from adaptive_apex.testing import forward_series as fsx
    import adaptive_apex.testing.forward_holds as fh
    s = EO.series()["A"]
    reg = t1r.REG
    reg.parent.mkdir(parents=True, exist_ok=True)
    reg.write_text(json.dumps({
        "strategy_id": "S-F308", "family": "breakout", "instrument": "F308.US",
        "spec_hash": "h", "scorecard_status": "T1", "verified_on": s[ADMIT_AT][0],
        "source_batch": "plant"}) + "\n", encoding="utf-8")
    cache = root / "cache"
    _plant(cache, len(s), len(s), symbol="F308.US")
    monkeypatch.setattr(t1r, "_CONSUMED_INDEX", None)
    monkeypatch.setattr(t1r, "series_spec", lambda i: {"symbol": "F308.US"})
    monkeypatch.setattr(t1r, "asset_class_of", lambda i: "equity")
    monkeypatch.setattr(fh, "screening_held", lambda strategies, root=None: {})
    # the vendor's answer on a day: the bars up to and including it, so each
    # cycle sees one more stretch of history, as the live loop does
    monkeypatch.setattr(t1r, "get_daily", lambda sp, fetched_on: [b for b in s if b[0] <= fetched_on])
    real = fsx.consumable
    monkeypatch.setattr(t1r, "consumable",
                        lambda ser, sym, iv="1d", **kw: real(ser, sym, iv, cache_dir=cache))


def _t1_telemetry(t1r):
    p = t1r.TELEMETRY
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines()
            if l.strip()] if p.exists() else []


def test_twin_green_one_cycle_carries_t1s_telemetry_into_the_forward_intake(tmp_path, monkeypatch):
    row, intake, touched, t1r = _cycle(tmp_path, monkeypatch)
    assert row["t1_rc"] == 0, row["station_tails"]
    tel = _t1_telemetry(t1r)
    trades = [r for r in tel if r.get("shape") == "trade"]
    assert trades, "T1 wrote no trade on the planted estate: the seam below would be vacuous"
    assert "S-F308" in (row["intake_reports"][0].get("deferred") or {}), row["intake_reports"][0]
    assert intake, f"the forward intake emitted nothing T1 wrote: {row['intake_reports'][-1]}"
    assert {r.get("strategy_id") for r in intake} == {"S-F308"}
    assert "monitor_error" not in row["forward_learning"], row["forward_learning"]
    assert not touched, f"a live store was touched by the planted cycle: {touched}"


def test_plant_red_a_station_writing_where_the_next_stage_never_reads_is_caught(tmp_path, monkeypatch):
    """THE PLANT: T1's telemetry moved to a path the intake does not read, the
    shape of the estate's costliest seam faults. The cycle still exits 0 and
    T1 still trades; only the whole-cycle run sees that nothing arrived."""
    row, intake, touched, t1r = _cycle(
        tmp_path, monkeypatch, moved={"TELEMETRY": pathlib.Path("data/tester/telemetry_moved.jsonl")})
    assert row["t1_rc"] == 0
    assert [r for r in _t1_telemetry(t1r) if r.get("shape") == "trade"]
    assert intake == [], "the plant did not break the seam"
    assert not any(r.get("deferred") for r in row["intake_reports"]), "the intake still saw T1"
    assert not touched


def test_the_other_stations_are_named_as_not_run(tmp_path, monkeypatch):
    row, _intake, _touched, _ = _cycle(tmp_path, monkeypatch)
    for s in ("t0_parity_run.py", "t2_live_run.py"):
        assert "not run on this planted estate" in row["station_tails"][s]["tail"]
