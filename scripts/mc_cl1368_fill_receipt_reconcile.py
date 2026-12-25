"""F315 / CL-1368 gate: the venue book refuses a held store its receipts contradict, and only that.

Each world writes a held fills store (one or two venues, 2-12 fills) in a temp root, runs the SHIPPED
backfill (`scripts/receipt_events.run`) to receipt it, then applies at most one act drawn from the
R24 menu: nothing, a new fill held after the backfill, an edit of one field the book reads, a
deletion, a second row under one id with another payload, another venue reusing an id, or a forged
chain row. The book (`testing/venue_book.read_book`, the live-path wiring with HELD/RUNS/REAL/CHAIN
pointed at the temp root) and the backfill are then read again. No live store is read or written.
Pre-registered in research/R-CL1368-fill-receipt-reconcile.md, section "Simulation pre-registration".

    py -3.14 scripts/mc_cl1368_fill_receipt_reconcile.py --fresh 20261224 [--out PATH]
    add --plant-blind to run the RED plant (the book reads no chain: the pre-CL-1368 book)
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import pathlib
import random
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.reporting import receipts                       # noqa: E402
from adaptive_apex.testing import venue_book as VB                  # noqa: E402

R24 = {
    "red": ["--plant-blind: the book reads no chain (the pre-CL-1368 book); MUST breach G1 and G2"],
    "green": [
        "G1 every world whose held store was EDITED in a field the book reads, had a receipted fill "
        "DELETED, or holds one id twice with two payloads reads the book UNMEASURED with the "
        "CL-1368 reason: misses == 0",
        "G2 no world whose act leaves the store what was receipted (none, a new unreceipted fill, "
        "another venue reusing an id, a forged chain row) is refused by CL-1368: false refusals == 0",
        "G3 the backfill never receipts a contradicted fill again: fill receipts on the chain after "
        "the second pass == fill receipts after the first + new keys only; count of breaches == 0",
        "G4 another venue reusing a receipted id gets its own receipt on the second pass: misses == 0",
        "G5 a forged chain row leaves the book reading UNATTESTED in its why, never 'attested': "
        "count of breaches == 0"],
    "reported_not_gated": ["worlds per act", "book states per act"],
    "same_path": "scripts/receipt_events.run and testing.venue_book.read_book (fills=None, live wiring)",
    "seeds": {"fixed": [1368], "fresh": "the run day"},
    "replicates": {"worlds_per_seed": 200, "fills_per_world": [2, 12]},
}

ON = "2026-10-12"
T0 = 1791590400                         # 2026-10-10 00:00 UTC, after the framework's grant
ACTS = ["none", "new_unreceipted", "edit", "delete", "dup_conflict", "other_venue", "forge_chain"]
CONTRADICTING = {"edit", "delete", "dup_conflict"}
MARKS = {"XBTGBP": 45000.0, "XBTUSD": 45000.0}   # a priori, near the fills drawn
EDIT_FIELDS = ["price", "quantity", "fee", "side", "executed_at", "symbol"]


def _backfill():
    spec = importlib.util.spec_from_file_location(
        "receipt_events_mc1368", REPO / "scripts" / "receipt_events.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _fills(rnd, n):
    out, t = [], T0
    for i in range(n):
        t += rnd.randint(60, 8000)
        out.append({"fill_id": f"F{i}-{rnd.randrange(10**6)}", "venue": "kraken",
                    "symbol": "XBTGBP", "side": "buy" if i % 2 == 0 else "sell",
                    "quantity": round(rnd.uniform(0.001, 0.05), 6),
                    "price": round(rnd.uniform(40000, 50000), 1),
                    "fee": round(rnd.uniform(0.01, 2.0), 4), "fee_bps": 40.0,
                    "executed_at": float(t), "captured_on": ON})
    if n % 2:                           # close the book so no mark is needed
        last = dict(out[-1], fill_id=f"F{n}-close", side="sell" if out[-1]["side"] == "buy" else "buy",
                    executed_at=float(t + 60))
        out.append(last)
    return out


def _write(path, rows):
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def _edit(rnd, f):
    k = rnd.choice(EDIT_FIELDS)
    g = dict(f)
    if k == "price":
        g[k] = f[k] - 100.0
    elif k == "quantity":
        g[k] = round(f[k] * 2, 6)
    elif k == "fee":
        g[k] = 0.0
    elif k == "side":
        g[k] = "sell" if f[k] == "buy" else "buy"
    elif k == "executed_at":
        g[k] = f[k] + 86400.0
    else:
        g[k] = "XBTUSD"
    return g


def _book(root):
    return VB.read_book("kraken", ON, marks=MARKS)


def run(seed, worlds, plant):
    rnd = random.Random(seed)
    bf = _backfill()
    tallies = {g: 0 for g in ("G1", "G2", "G3", "G4", "G5")}
    per_act = {a: {} for a in ACTS}
    saved = (VB.HELD, VB.REAL, VB.RUNS, VB.CHAIN)
    try:
        for _w in range(worlds):
            act = rnd.choice(ACTS)
            with tempfile.TemporaryDirectory() as td:
                root = pathlib.Path(td)
                fwd = root / "data" / "forward"
                fwd.mkdir(parents=True)
                held_p = fwd / "fills_unattributed.jsonl"
                held = _fills(rnd, rnd.randint(*R24["replicates"]["fills_per_world"]))
                _write(held_p, held)
                chain = receipts.chain_path(str(root))
                bf.run(str(root))
                n_first = sum(1 for r in receipts._read_rows(chain)[0] if r["kind"] == "fill")
                new_keys = 0
                if act == "new_unreceipted":
                    extra = dict(held[-1], fill_id="NEW-1", executed_at=held[-1]["executed_at"] + 30)
                    extra2 = dict(extra, fill_id="NEW-2", side="sell" if extra["side"] == "buy" else "buy",
                                  executed_at=extra["executed_at"] + 30)
                    held += [extra, extra2]
                    new_keys = 2
                elif act == "edit":
                    i = rnd.randrange(len(held))
                    held[i] = _edit(rnd, held[i])
                elif act == "delete":
                    held.pop(rnd.randrange(len(held)))
                elif act == "dup_conflict":
                    i = rnd.randrange(len(held))
                    held.append(dict(held[i], fee=held[i]["fee"] + 1.0))
                elif act == "other_venue":
                    i = rnd.randrange(len(held))
                    held.append(dict(held[i], venue="ibkr", symbol="ISUS"))
                    new_keys = 1
                elif act == "forge_chain":
                    cp = pathlib.Path(chain)
                    lines = cp.read_text(encoding="utf-8").splitlines()
                    j = rnd.randrange(len(lines))
                    row = json.loads(lines[j])
                    row["event"]["price"] = "1.0"
                    lines[j] = json.dumps(row, sort_keys=True)
                    cp.write_text("\n".join(lines) + "\n", encoding="utf-8")
                _write(held_p, held)
                VB.HELD, VB.REAL = held_p, fwd / "telemetry.jsonl"
                VB.RUNS = fwd / "fill_capture_runs.jsonl"
                VB.CHAIN = pathlib.Path(chain) if plant is None else root / "no-chain" / "chain.jsonl"
                r = _book(root)
                refused = r.state == VB.UNMEASURED and "CL-1368" in r.why
                per_act[act][r.state] = per_act[act].get(r.state, 0) + 1
                if act in CONTRADICTING and not refused:
                    tallies["G1"] += 1
                if act not in CONTRADICTING and refused:
                    tallies["G2"] += 1
                if act == "forge_chain" and plant is None and (
                        "UNATTESTED" not in r.why or " attested on" in r.why):
                    tallies["G5"] += 1
                if act != "forge_chain":
                    bf.run(str(root))
                    rows = receipts._read_rows(chain)[0]
                    n_second = sum(1 for x in rows if x["kind"] == "fill")
                    if n_second != n_first + new_keys:
                        tallies["G3"] += 1
                    if act == "other_venue" and receipts.find(
                            chain, kind="fill", key="fill_id", value=held[-1]["fill_id"],
                            match={"venue": "ibkr"}) is None:
                        tallies["G4"] += 1
    finally:
        VB.HELD, VB.REAL, VB.RUNS, VB.CHAIN = saved
    return {"seed": seed, "plant": plant, "worlds": worlds, "tallies": tallies,
            "per_act": per_act, "green": all(v == 0 for v in tallies.values())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", required=True)
    ap.add_argument("--out")
    ap.add_argument("--worlds", type=int, default=R24["replicates"]["worlds_per_seed"])
    ap.add_argument("--plant-blind", action="store_true")
    a = ap.parse_args()
    plant = "blind" if a.plant_blind else None
    res = {"R24": R24, "runs": [run(s, a.worlds, plant) for s in (1368, int(a.fresh))]}
    res["green"] = all(r["green"] for r in res["runs"])
    text = json.dumps(res, indent=1, default=str)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text + "\n", a.out)
    for r in res["runs"]:
        print(r["seed"], r["plant"], r["tallies"], r["per_act"])
    print("GREEN" if res["green"] else "NOT GREEN")


if __name__ == "__main__":
    main()
