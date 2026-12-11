"""Gate for R-CL1405-1 (F325 / CL-1405): a Sharia PASS past its window.

Pre-registration: `research/R-CL1405-lapsed-approvals.md` section 4 (commit
2dedc6e8), criteria C1-C7. This script is committed ALONE, before any scored
run. Deterministic: no random draws, no clock (`ON` is a literal).

Nothing is built: the row is ruling-held (Sharia and universe). The gate
therefore carries the recommendation (O1, refinements R1-R4) as two candidate
functions of its own, `sweep_lapsed` and `bridge_o1`, the specification a
build must reproduce after the ruling. Every reader it scores is the REAL one:
`ScreenOnTouchGate.route`, `universe_screener`, `build_synced_universe`, and
the testing stage's `forward_holds.screening_of` (`screening_stage.resolve`).

Inputs are COPIES of the live tree's stores, read only, into a scratch root.

    py -3.14 scripts/mc_cl1405_lapsed_approvals.py --live C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod
"""

from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

import yaml  # noqa: E402

from adaptive_apex.governance.gate_report import write_record  # noqa: E402

from adaptive_apex.prospecting import universe_files as UF  # noqa: E402
from adaptive_apex.prospecting.creation_universe_sync import (  # noqa: E402
    build_synced_universe, write_synced)
from adaptive_apex.prospecting.screening_gate import (  # noqa: E402
    APPROVED, ScreenOnTouchGate, ScreenVerdict, ScreeningBuckets,
    universe_screener)

ON = "2026-12-11"
WINDOW = "2026-12-31"          # run_prospecting's quarter end for ON
R24 = "deterministic: no draws; the seed leg of FIX_DRILL step 13 does not apply"


# --------------------------------------------------------------------------
# The recommendation, as a specification (R1-R4).
# --------------------------------------------------------------------------

def lapsed(buckets, on):
    """R1: approved verdicts whose window closed before `on` (inclusive end)."""
    return [v for v in buckets.all_verdicts()
            if v.bucket == APPROVED and v.valid_until is not None
            and v.valid_until < on]


def class_of(instrument, venue, *, snapshot_class, hand):
    """R2: newest snapshot class, else venue and spelling."""
    if instrument in snapshot_class:
        return snapshot_class[instrument]
    if venue == "kraken":
        return "crypto"
    if instrument.endswith(".FOREX"):
        return "forex"
    if any(isinstance(s, dict) and s.get("symbol") == instrument
           for s in (hand.get("commodities") or [])):
        return "commodity"
    return "equity"


def sweep_lapsed(gate, on, *, snapshot_class, hand):
    """R1-R3: re-screen every lapsed PASS through the tick's own gate, on the
    same shelf. Returns the instruments re-screened."""
    done = []
    for v in lapsed(gate.buckets, on):
        cls = class_of(v.instrument, v.venue, snapshot_class=snapshot_class,
                       hand=hand)
        gate.route(v.instrument, v.venue, cls, on)
        done.append(v.instrument)
    return done


def bridge_o1(buckets_path, on):
    """R4: the bridge refuses a PASS whose window has closed."""
    data = json.loads(Path(buckets_path).read_text(encoding="utf-8"))
    keep = [v for v in data["verdicts"]
            if not (v.get("bucket") == APPROVED and v.get("valid_until")
                    and v["valid_until"] < on)]
    tmp = Path(buckets_path).with_suffix(".o1.json")
    write_record(json.dumps(dict(data, verdicts=keep)), tmp)   # scratch root, not a record
    return build_synced_universe(str(tmp))


# --------------------------------------------------------------------------
# Harness.
# --------------------------------------------------------------------------

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:16]


def _refuse(cls):
    def screener(instrument, venue, on):
        raise RuntimeError(f"{cls} screener called for {instrument}: the gate "
                           "carries forex/commodity screeners only")
    return screener


def make_root(live, tag):
    root = Path(tempfile.mkdtemp(prefix=f"cl1405_{tag}_"))
    for rel in ("config/instrument_universe.yaml",
                "data/prospecting/instrument_universe_discovered.yaml",
                "data/prospecting/screen_buckets.json",
                "data/compliance/screening_register.jsonl"):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(Path(live) / rel, root / rel)
    return root


def load_yaml(p):
    return yaml.safe_load(Path(p).read_text(encoding="utf-8")) or {}


def gate_for(root, buckets):
    hand = load_yaml(root / "config/instrument_universe.yaml")
    disc = load_yaml(UF.machine_path(UF.DISCOVERED, root))
    ruled = universe_screener(hand, disc, pass_valid_until=WINDOW)
    return ScreenOnTouchGate(buckets, {"forex": ruled, "commodity": ruled,
                                       "equity": _refuse("equity"),
                                       "crypto": _refuse("crypto")}), hand


def write_sync(root, universe):
    write_synced(universe, str(UF.machine_path(UF.SYNCED, root)), on=ON)


def testing_status(root, instruments):
    from adaptive_apex.testing import forward_holds as fh
    fh._UNIVERSE.pop(str(root), None)
    return {i: fh.screening_of(i, root=str(root)).status for i in instruments}


def synced_symbols(universe):
    return {e["symbol"] for es in universe.values() for e in es}


def mirror(sym):
    p = sym.split(".")[0]
    return f"{p[3:]}{p[:3]}.FOREX"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", required=True)
    a = ap.parse_args()
    live = Path(a.live)
    print("R24:", R24)
    print("ON", ON, "WINDOW", WINDOW)
    for rel in ("config/instrument_universe.yaml",
                "data/prospecting/instrument_universe_discovered.yaml",
                "data/prospecting/screen_buckets.json",
                "data/compliance/screening_register.jsonl"):
        p = live / rel
        n = sum(1 for _ in open(p, encoding="utf-8"))
        print(f"input {rel}: sha256 {sha(p)} lines {n}")
    snaps = sorted(glob.glob(str(live / "data/prospecting/universe_u-*.json")))
    snapshot_class = {}
    for f in snaps:
        try:
            for n in json.load(open(f, encoding="utf-8"))["nodes"]:
                snapshot_class[n["instrument"]] = n["asset_class"]
        except (ValueError, KeyError):
            continue
    print(f"input snapshots: {len(snaps)} files, {len(snapshot_class)} instruments")
    res = {}

    # C1 — O0 reproduced on the real record.
    r0 = make_root(live, "o0")
    b0 = ScreeningBuckets.load(r0 / "data/prospecting/screen_buckets.json")
    lap0 = [v.instrument for v in lapsed(b0, ON)]
    u0 = build_synced_universe(str(r0 / "data/prospecting/screen_buckets.json"))
    write_sync(r0, u0)
    st0 = testing_status(r0, lap0)
    n_pass0 = sum(1 for s in st0.values() if s == "PASS")
    n_sync0 = len(set(lap0) & synced_symbols(u0))
    res["C1"] = (n_pass0 == n_sync0 == len(lap0) and len(lap0) > 0,
                 f"lapsed {len(lap0)}, synced {n_sync0}, testing PASS {n_pass0}")

    # C2 — O1 on the real record.
    r1 = make_root(live, "o1")
    bp = r1 / "data/prospecting/screen_buckets.json"
    b1 = ScreeningBuckets.load(bp)
    before = {(v.instrument, v.venue): v for v in b1.all_verdicts()}
    g1, hand = gate_for(r1, b1)
    swept = sweep_lapsed(g1, ON, snapshot_class=snapshot_class, hand=hand)
    b1.save(bp)
    u1 = bridge_o1(bp, ON)
    write_sync(r1, u1)
    after = {(v.instrument, v.venue): v for v in b1.all_verdicts()}
    still = lapsed(b1, ON)
    moved_inwin = [k for k, v in before.items()
                   if not (v.bucket == APPROVED and (v.valid_until or "9999") < ON)
                   and (after[k].bucket, after[k].screened_on, after[k].valid_until)
                   != (v.bucket, v.screened_on, v.valid_until)]
    st1 = testing_status(r1, lap0)
    pass1 = [i for i, s in st1.items() if s == "PASS"]
    reapproved = {i for (i, _), v in after.items()
                  if i in set(lap0) and v.bucket == APPROVED}
    lost = (set(lap0) & synced_symbols(u0)) - synced_symbols(u1)
    exp_lost = set(lap0) - reapproved
    res["C2"] = (not still and not moved_inwin and not pass1 and lost == exp_lost,
                 f"swept {len(swept)}, still lapsed {len(still)}, in-window moved "
                 f"{len(moved_inwin)}, testing PASS after {len(pass1)}, "
                 f"re-approved {len(reapproved)}, left synced {len(lost)} "
                 f"(expected {len(exp_lost)}); buckets after: "
                 + json.dumps({b: sum(1 for k in lap0 for kk, v in after.items()
                                      if kk[0] == k and v.bucket == b)
                               for b in ("approved", "pending_screen")}))

    # C3 — coverage: every mirror twin that read PASS still does.
    twins = [mirror(i) for i in lap0]
    t0 = testing_status(r0, twins)
    t1 = testing_status(r1, twins)
    lost_twins = [t for t in twins if t0[t] == "PASS" and t1[t] != "PASS"]
    res["C3"] = (not lost_twins,
                 f"twins {len(twins)}, PASS before {sum(s == 'PASS' for s in t0.values())}, "
                 f"PASS after {sum(s == 'PASS' for s in t1.values())}, lost {len(lost_twins)}")

    # C4 — plant: a lapsed approval still carrying a PASS note re-approves.
    r4 = make_root(live, "c4")
    dp = UF.machine_path(UF.DISCOVERED, r4)
    disc = load_yaml(dp)
    plant = "QQQXYZ.FOREX"
    disc.setdefault("forex", []).append({"symbol": plant, "source": "eodhd",
                                         "screening": "PASS-ratified-spot-conditions",
                                         "note": "plant C4"})
    write_record(yaml.safe_dump(disc), dp)   # scratch root, not a record
    bp4 = r4 / "data/prospecting/screen_buckets.json"
    b4 = ScreeningBuckets.load(bp4)
    b4.put(ScreenVerdict(instrument=plant, venue="ibkr", bucket=APPROVED,
                         basis="plant C4 PASS", screened_on="2026-09-09",
                         valid_until="2026-09-30"))
    g4, hand4 = gate_for(r4, b4)
    sweep_lapsed(g4, ON, snapshot_class=snapshot_class, hand=hand4)
    b4.save(bp4)
    v4 = b4.get(plant, "ibkr")
    u4 = bridge_o1(bp4, ON)
    res["C4"] = (v4.bucket == APPROVED and v4.valid_until == WINDOW
                 and plant in synced_symbols(u4),
                 f"plant {v4.bucket} until {v4.valid_until}, synced {plant in synced_symbols(u4)}")

    # C5 — plant: valid_until == ON is not swept and stays synced.
    r5 = make_root(live, "c5")
    bp5 = r5 / "data/prospecting/screen_buckets.json"
    b5 = ScreeningBuckets.load(bp5)
    edge = "EDGEXX.FOREX"
    b5.put(ScreenVerdict(instrument=edge, venue="ibkr", bucket=APPROVED,
                         basis="plant C5 PASS", screened_on="2026-10-01",
                         valid_until=ON))
    g5, hand5 = gate_for(r5, b5)
    sw5 = sweep_lapsed(g5, ON, snapshot_class=snapshot_class, hand=hand5)
    b5.save(bp5)
    u5 = bridge_o1(bp5, ON)
    v5 = b5.get(edge, "ibkr")
    res["C5"] = (edge not in sw5 and v5.valid_until == ON and v5.bucket == APPROVED
                 and edge in synced_symbols(u5),
                 f"swept {edge in sw5}, bucket {v5.bucket} until {v5.valid_until}, "
                 f"synced {edge in synced_symbols(u5)}")

    # C6 — R1: a second sweep on the same ON re-screens nothing.
    again = sweep_lapsed(g1, ON, snapshot_class=snapshot_class, hand=hand)
    res["C6"] = (not again, f"second sweep re-screened {len(again)}")

    # C7 — R4: the bridge alone, no sweep, keeps every lapsed PASS out.
    r7 = make_root(live, "c7")
    u7 = bridge_o1(r7 / "data/prospecting/screen_buckets.json", ON)
    leak = set(lap0) & synced_symbols(u7)
    res["C7"] = (not leak, f"lapsed in synced without the sweep: {len(leak)}")

    ok = True
    for k in sorted(res):
        passed, detail = res[k]
        ok &= passed
        print(f"{k} {'PASS' if passed else 'FAIL'}: {detail}")
    print("GATE", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
