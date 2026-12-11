"""F325 / CL-1405 — a Sharia PASS past its window (R-CL1405-1, RULED yes,
ledger addendum 1701; four-step note research/R-CL1405-lapsed-approvals.md,
gate scripts/mc_cl1405_lapsed_approvals.py at d5675efb, results 505e4f7e).

The defect: `creation_universe_sync.build_synced_universe` copied every
approved ibkr verdict without reading `valid_until`, and `ScreenOnTouchGate`
re-screens a lapsed PASS only when something routes it, which only snapshot
nodes are. So an approval whose instrument left (or never entered) the
snapshot kept reaching creation and read PASS at the testing gate
(`forward_holds.screening_of`) forever (74 FOREX mirrors, measured).

The plant (`test_plant_*`) is RED on the pre-fix code: the lapsed PASS is
synced and reads PASS at testing. Its twin (`test_twin_*`) is GREEN on
both: an in-window PASS and one whose window ends today stay synced and PASS.
"""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from adaptive_apex.prospecting import universe_files as UF
from adaptive_apex.prospecting.creation_universe_sync import (
    build_synced_universe, sync_and_report)
from adaptive_apex.prospecting.screening_gate import (
    APPROVED, PENDING, ScreenOnTouchGate, ScreenVerdict, ScreeningBuckets,
    universe_screener)

ON = "2026-12-11"
WINDOW = "2026-12-31"
LAPSED = "AUDEUR.FOREX"      # a mirror spelling, in no universe file today
TWIN = "EURAUD.FOREX"        # its twin, in window
EDGE = "EDGEXX.FOREX"        # window ends today: inclusive, not lapsed
HAND = {"forex": [{"symbol": "EURUSD.FOREX", "source": "eodhd",
                   "screening": "PASS-ratified-spot-conditions"}],
        "commodities": [{"symbol": "XAUUSD.FOREX", "source": "eodhd",
                         "screening": "PASS-ratified-spot-conditions"}]}


def _v(inst, until, *, venue="ibkr", bucket=APPROVED, on="2026-09-09"):
    return ScreenVerdict(instrument=inst, venue=venue, bucket=bucket,
                         basis=f"catalogue discovery (addendum 231): PASS {inst}",
                         screened_on=on, valid_until=until)


def _root(tmp_path, verdicts, *, discovered=None):
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "instrument_universe.yaml").write_text(
        yaml.safe_dump(HAND), encoding="utf-8")
    pdir = tmp_path / "data" / "prospecting"
    pdir.mkdir(parents=True)
    if discovered is not None:
        UF.machine_path(UF.DISCOVERED, tmp_path).write_text(
            yaml.safe_dump(discovered), encoding="utf-8")
    b = ScreeningBuckets()
    for v in verdicts:
        b.put(v)
    b.save(pdir / "screen_buckets.json")
    return tmp_path


def _sync(root):
    sync_and_report(str(root / "data/prospecting/screen_buckets.json"),
                    str(UF.machine_path(UF.SYNCED, root)), on=ON)
    synced = yaml.safe_load(UF.machine_path(UF.SYNCED, root).read_text(
        encoding="utf-8")) or {}
    return {e["symbol"] for es in synced.values() for e in (es or [])}


def _testing(root, inst):
    from adaptive_apex.testing import forward_holds as fh
    fh._UNIVERSE.pop(str(root), None)
    return fh.screening_of(inst, root=str(root)).status


def _gate(root, buckets):
    disc_p = UF.machine_path(UF.DISCOVERED, root)
    disc = (yaml.safe_load(disc_p.read_text(encoding="utf-8"))
            if disc_p.exists() else {}) or {}
    ruled = universe_screener(HAND, disc, pass_valid_until=WINDOW)

    def refuse(cls):
        def s(instrument, venue, on):
            raise AssertionError(f"{cls} screener called for {instrument}")
        return s
    return ScreenOnTouchGate(buckets, {"forex": ruled, "commodity": ruled,
                                       "equity": refuse("equity"),
                                       "crypto": refuse("crypto")})


# --- the plant and its twin (R4: the bridge) ------------------------------

def test_plant_lapsed_pass_never_reaches_synced_file_or_reads_pass(tmp_path):
    """RED on the pre-fix code: the bridge copied the lapsed approval and the
    testing gate read its basis as PASS."""
    root = _root(tmp_path, [_v(LAPSED, "2026-09-30"), _v(TWIN, WINDOW)])
    synced = _sync(root)
    assert LAPSED not in synced
    assert _testing(root, LAPSED) != "PASS"


def test_twin_in_window_and_boundary_pass_stay_synced_and_pass(tmp_path):
    root = _root(tmp_path, [_v(TWIN, WINDOW), _v(EDGE, ON, on="2026-10-01")])
    synced = _sync(root)
    assert {TWIN, EDGE} <= synced
    assert _testing(root, TWIN) == "PASS"
    assert _testing(root, EDGE) == "PASS"


def test_bridge_refuses_a_lapsed_pass_with_no_sweep_run(tmp_path):
    """C7: a missed tick or a hand-run sync still keeps a lapsed PASS out;
    a verdict with no window (legacy fixture shape) is not called lapsed."""
    p = tmp_path / "b.json"
    p.write_text(json.dumps({"verdicts": [
        {"instrument": LAPSED, "venue": "ibkr", "bucket": "approved",
         "basis": "PASS", "screened_on": "2026-09-09",
         "valid_until": "2026-09-30"},
        {"instrument": "OLD-USD", "venue": "kraken", "bucket": "approved",
         "basis": "board", "screened_on": "2026-09-04"}]}), encoding="utf-8")
    u = build_synced_universe(str(p), on=ON)
    syms = {e["symbol"] for es in u.values() for e in es}
    assert LAPSED not in syms and "OLD-USD.CC" in syms
    # without a date the bridge cannot know a window closed: unchanged
    u0 = build_synced_universe(str(p))
    assert LAPSED in {e["symbol"] for es in u0.values() for e in es}


# --- the sweep (R1-R3) ----------------------------------------------------

def test_sweep_rescreens_a_lapsed_pass_to_pending_once(tmp_path):
    from adaptive_apex.prospecting.screening_gate import sweep_lapsed
    root = _root(tmp_path, [_v(LAPSED, "2026-09-30"), _v(TWIN, WINDOW),
                            _v(EDGE, ON, on="2026-10-01")])
    bp = root / "data/prospecting/screen_buckets.json"
    b = ScreeningBuckets.load(bp)
    before = {(v.instrument, v.venue): v for v in b.all_verdicts()}
    g = _gate(root, b)
    swept = sweep_lapsed(g, ON, snapshot_dir=root / "data/prospecting",
                         hand=HAND)
    assert swept == [LAPSED]
    assert b.get(LAPSED, "ibkr").bucket == PENDING
    # in-window and boundary verdicts untouched (C2, C5)
    assert b.get(TWIN, "ibkr") == before[(TWIN, "ibkr")]
    assert b.get(EDGE, "ibkr") == before[(EDGE, "ibkr")]
    # R1 / C6: a pending row with no window is not swept again
    assert sweep_lapsed(g, ON, snapshot_dir=root / "data/prospecting",
                        hand=HAND) == []
    b.save(bp)
    synced = _sync(root)
    assert LAPSED not in synced and {TWIN, EDGE} <= synced
    assert _testing(root, LAPSED) != "PASS"
    assert _testing(root, TWIN) == "PASS"


def test_sweep_reapproves_a_lapsed_pass_whose_note_still_passes(tmp_path):
    """C4: re-entry needs a positive determination, and a still-PASS note is
    one; the new window is the tick's, and the instrument stays synced."""
    from adaptive_apex.prospecting.screening_gate import sweep_lapsed
    plant = "QQQXYZ.FOREX"
    root = _root(tmp_path, [_v(plant, "2026-09-30")], discovered={
        "forex": [{"symbol": plant, "source": "eodhd",
                   "screening": "PASS-ratified-spot-conditions",
                   "note": "plant C4"}]})
    bp = root / "data/prospecting/screen_buckets.json"
    b = ScreeningBuckets.load(bp)
    assert sweep_lapsed(_gate(root, b), ON,
                        snapshot_dir=root / "data/prospecting",
                        hand=HAND) == [plant]
    v = b.get(plant, "ibkr")
    assert v.bucket == APPROVED and v.valid_until == WINDOW
    assert v.screened_on == ON
    b.save(bp)
    assert plant in _sync(root)


def test_sweep_class_newest_snapshot_first_then_venue_and_spelling(tmp_path):
    """R2: the class `route` needs comes from the newest snapshot naming the
    instrument, else from venue and spelling (the gate's own screener keys)."""
    from adaptive_apex.prospecting.screening_gate import lapsed_asset_class
    pdir = tmp_path
    (pdir / "universe_u-2026-09-01.json").write_text(json.dumps({"nodes": [
        {"instrument": "ODD.US", "asset_class": "equity"}]}), encoding="utf-8")
    (pdir / "universe_u-2026-10-01.json").write_text(json.dumps({"nodes": [
        {"instrument": "ODD.US", "asset_class": "commodity"}]}), encoding="utf-8")
    (pdir / "universe_u-2026-11-01.json").write_text("{not json",
                                                      encoding="utf-8")
    cls = lapsed_asset_class(
        [("ODD.US", "ibkr"), ("ZZZ-USD", "kraken"), (LAPSED, "ibkr"),
         ("XAUUSD.FOREX", "ibkr"), ("SOME.US", "ibkr")],
        snapshot_dir=pdir, hand=HAND)
    assert cls == {"ODD.US": "commodity", "ZZZ-USD": "crypto",
                   LAPSED: "forex", "XAUUSD.FOREX": "forex",
                   "SOME.US": "equity"}


def test_sweep_with_nothing_lapsed_reads_no_snapshot(tmp_path):
    from adaptive_apex.prospecting.screening_gate import sweep_lapsed
    root = _root(tmp_path, [_v(TWIN, WINDOW)])
    b = ScreeningBuckets.load(root / "data/prospecting/screen_buckets.json")
    # a snapshot dir that does not exist is never opened
    assert sweep_lapsed(_gate(root, b), ON, snapshot_dir=tmp_path / "nope",
                        hand=HAND) == []
