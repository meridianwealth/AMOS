r"""MC gate for F95 / CL-332: does paper's notional-free fx figure leave the USD 2.00 minimum out of the JUDGED charge?

Pre-registered in `artifacts/mc_f95_paper_fx_notional/preregistration.md` (sha1 beside it), written
and hashed before this file existed.

    py -3.14 scripts/mc_f95_paper_fx_notional.py --seed 20261020
    py -3.14 scripts/mc_f95_paper_fx_notional.py --seed 7 --plant restate_dropped

The reconciliation it tests: under ruling 737's condition 2 the paper twin charges the registry RATE
and T2 adds the flat and impact at the deployed size (`framework_deployment.restate`); CL-332's remedy
puts the minimum into paper itself. Invariants W1-W5 and the three plants are the pre-registration's.
Nothing live is written: the store reads are read-only, the identity check steps a scratch state file,
and the record goes through `gate_report.write_record`.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import math
import random
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.execution.cost_registry import build_default_registry  # noqa: E402
from adaptive_apex.testing import framework_deployment as FD  # noqa: E402
from adaptive_apex.testing import t1_paper as T1  # noqa: E402
from adaptive_apex.testing.asset_access import SIDE_COST_BY_CLASS  # noqa: E402
from adaptive_apex.testing.containment import COST_MARGIN, contain_cost  # noqa: E402
from adaptive_apex.testing.cost_dial import CostDial, resolve_cost_dial  # noqa: E402

R24 = {
    "red": [
        "--plant restate_dropped: T2's restatement returns the fills unchanged, so the minimum never reaches the judged charge - W1 RED",
        "--plant g10_fed_class_rate: the G10 design fed the class figure instead of the registry rate - W3 RED",
        "--plant identity_no_exit_charge: the equity replay forgets the exit charge - W4 RED",
    ],
    "green": [
        "W1 paper's per-fill charge plus T2's restatement covers the all-in per side at each live fx strategy's deployed size, the restatement equal to the flat per side",
        "W2 the CL-332 remedy over-charges by exactly the flat per side (> 0.1 bps) at every drawn size where the minimum binds",
        "W3 over 2,000 seeded worlds the G10 design contains every time and the CL-332 design fails wherever the flat exceeds the rate",
        "W4 the multiplicative equity replay equals step_paper on a seeded synthetic series to 1e-12",
        "W5 the rule signals are identical under two charges, so addendum 789's window rule restarts nothing on a paper cost change",
    ],
    "same_path": "the plants monkeypatch framework_deployment.restate, the G10 charge function, or the replay's exit factor; the worlds are the seed's",
    "seeds": {"fixed": [20261020, 7], "fresh": "1020, run once and recorded"},
}

OUT = REPO / "artifacts" / "mc_f95_paper_fx_notional"
AS_OF = date(2026, 10, 20)
LIVE = {"S-BG-7669": "CHFSGD.FOREX", "S-BG-7685": "CHFZAR.FOREX"}
VOID = {"S-BG-7900": "MXNZAR.FOREX", "S-BG-7903": "MXNZAR.FOREX"}
NOTIONALS = [1_000.0, 2_500.0, 5_000.0, 10_000.0, 100_000.0]
MATERIAL_BPS = 0.1
N_WORLDS = 2_000
STATUS = REPO / "data" / "tester" / "t2_status.json"
TELEMETRY = REPO / "data" / "tester" / "telemetry.jsonl"


def per_side(inst: str, notional: float, on: date = AS_OF) -> dict:
    d = resolve_cost_dial(instrument=inst, on=on, notional_usd=notional)
    if not isinstance(d, CostDial):
        raise SystemExit(f"{inst}: dial absent at {notional}: {d.reason}")
    return {"notional_usd": notional, "schedule": f"{d.schedule_id}@{d.schedule_version}",
            "rate": d.dial_bps / 2.0, "flat": d.at_notional["flat_round_trip_bps"] / 2.0,
            "all_in": d.at_notional["total_round_trip_bps"] / 2.0,
            "all_in_rt": d.at_notional["total_round_trip_bps"]}


def g10_charge(inst: str, on: date, notional: float) -> float:
    """Condition 2's paper charge: the registry RATE per side as of the fill's day."""
    return per_side(inst, notional, on)["rate"]


def cl332_charge(inst: str, on: date, notional: float) -> float:
    """CL-332's remedy: the all-in per side at the notional, minimum included, IN PAPER."""
    return per_side(inst, notional, on)["all_in"]


def exit_factor(c: float) -> float:
    return 1.0 - c


@contextlib.contextmanager
def planted(plant: str):
    global g10_charge, exit_factor
    saved = (FD.restate, g10_charge, exit_factor)
    try:
        if plant == "restate_dropped":
            FD.restate = lambda fills, deployment: [float(x) for x in fills]
        elif plant == "g10_fed_class_rate":
            g10_charge = lambda inst, on, notional: SIDE_COST_BY_CLASS["fx"] * 1e4
        elif plant == "identity_no_exit_charge":
            exit_factor = lambda c: 1.0
        yield
    finally:
        FD.restate, g10_charge, exit_factor = saved


def deployed_dials() -> dict:
    """Each live strategy's T2 deployment block, read-only from the status store."""
    st = json.loads(STATUS.read_text(encoding="utf-8")).get("status", {})
    return {sid: ((st.get(sid) or {}).get("cost") or {}).get("deployed") for sid in LIVE}


def paper_trades() -> dict:
    out = {sid: [] for sid in LIVE}
    with TELEMETRY.open(encoding="utf-8") as fh:
        for line in fh:
            if '"trade"' not in line:
                continue
            r = json.loads(line)
            if r.get("shape") == "trade" and r.get("strategy_id") in out and r.get("stage") == "T1":
                out[r["strategy_id"]].append({"date": r["decided_on"][:10], "charge_bps": float(r["shortfall"]["explicit"]),
                                              "fill": float(r["fills"][0]["px"]), "decision": float(r["decision_price"])})
    for sid, rows in out.items():
        rows.sort(key=lambda x: x["date"])
        for k, row in enumerate(rows):   # paper alternates: entry, exit, entry, ...
            row["side"] = "entry" if k % 2 == 0 else "exit"
    return out


def replay_factor(rows, charge_of) -> float:
    """equity_alt / equity_recorded, by step_paper's own arithmetic per fill."""
    f = 1.0
    for row in rows:
        c0, c1 = row["charge_bps"] / 1e4, charge_of(row) / 1e4
        if row["side"] == "entry":
            f *= (1.0 + c0) / (1.0 + c1)
        else:
            f *= exit_factor(c1) / exit_factor(c0)
    return f


def world_identity(seed: int) -> dict:
    """W4 and W5 on a seeded synthetic series in a scratch state file: step_paper at charge a, at
    charge b, and the replay from a to b. No live store is touched."""
    rng = random.Random(seed)
    px, series = 1.5, []
    for k in range(330):
        px *= math.exp(rng.gauss(0.0, 0.006))
        series.append((f"{2024 + k // 300}-{1 + (k % 300) // 25:02d}-{1 + k % 25:02d}", px))
    #: k = 0.5 so the seeded path trades often enough for the identity to mean something; the
    #: break test found k = 1.0 left two trades, and W4 now asks for at least six.
    params = {"N": 20, "k": 0.5}
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        for tag, c in (("a", 6.2e-4), ("b", 0.676e-4)):
            st, te = Path(tmp) / f"s{tag}.jsonl", Path(tmp) / f"t{tag}.jsonl"
            r = T1.step_paper(st, te, strategy_id="PLANT", family="stretch_reversion", instrument="PLANT",
                              params=params, series=series, cost_side=c, start_after=series[60][0])
            out[tag] = r
    rows = [{"side": "entry" if t["side"] == "buy" else "exit", "charge_bps": 6.2} for t in out["a"]["trades"]]
    pred = out["a"]["equity"] * replay_factor(rows, lambda row: 0.676)
    sig_a = [(t["date"], t["side"]) for t in out["a"]["trades"]]
    sig_b = [(t["date"], t["side"]) for t in out["b"]["trades"]]
    return {"trades": len(sig_a), "equity_a": out["a"]["equity"], "equity_b": out["b"]["equity"],
            "equity_b_replayed": pred, "abs_err": abs(pred - out["b"]["equity"]),
            "W4": len(sig_a) >= 6 and abs(pred - out["b"]["equity"]) <= 1e-12,
            "W5": sig_a == sig_b and len(sig_a) >= 6}


def world(seed: int) -> dict:
    res: dict = {"as_of": str(AS_OF), "paper_fx_side_bps": SIDE_COST_BY_CLASS["fx"] * 1e4,
                 "live": LIVE, "void_by_ruling": VOID}
    paper = SIDE_COST_BY_CLASS["fx"] * 1e4
    # M1 — per-side figures at the decision sizes
    dep = deployed_dials()
    m1 = {}
    for sid, inst in LIVE.items():
        rows = [per_side(inst, n) for n in NOTIONALS]
        d = (dep.get(sid) or {}).get("dial_at_deployed")
        if d:
            rows.append(dict(per_side(inst, float(d["notional_usd"])), deployed=True))
        for r in rows:
            r["paper_minus_all_in"] = paper - r["all_in"]
            r["paper_minus_rate"] = paper - r["rate"]
        m1[sid] = rows
    res["M1"] = m1
    # M2 — the spread convention of ruling R2 against the class figure's sum
    reg = build_default_registry()
    res["M2"] = sorted(({"instrument": s.instrument_id, "version": s.version,
                         "class_form_side": s.spread_bps + s.commission_bps,
                         "ruling_r2_side": s.spread_bps / 2.0 + s.commission_bps}
                        for s in reg.schedules if s.asset_class == "fx" and s.effective_to is None),
                       key=lambda x: -x["class_form_side"])
    # W1 — the minimum reaches the judged charge through T2's restatement
    w1, w1_detail = True, {}
    for sid, inst in LIVE.items():
        block = dep.get(sid)
        d = (block or {}).get("dial_at_deployed")
        if not d:
            w1 = False
            w1_detail[sid] = "no deployed dial: the restatement cannot be read"
            continue
        ps = per_side(inst, float(d["notional_usd"]))
        restated = FD.restate([paper], block)[0]
        added = restated - paper
        ok = restated + 1e-9 >= ps["all_in"] and abs(added - ps["flat"]) <= 1e-6 + 1e-4 * ps["flat"]
        w1 = w1 and ok
        w1_detail[sid] = {"deployed_usd": d["notional_usd"], "restated_per_fill": restated,
                          "added": added, "flat_per_side": ps["flat"], "all_in_per_side": ps["all_in"], "ok": ok}
    res["W1"], res["W1_detail"] = w1, w1_detail
    res.update(containment_worlds(seed, paper))
    # M3 — paper equity before/after, from the recorded trade rows (exact identity)
    trades = paper_trades()
    m3 = {}
    for sid, inst in LIVE.items():
        rows = trades[sid]
        d = (dep.get(sid) or {}).get("dial_at_deployed") or {}
        n_dep = float(d.get("notional_usd") or 5_000.0)
        m3[sid] = {"fills": rows,
                   "factor_G10": replay_factor(rows, lambda r, i=inst: g10_charge(i, date.fromisoformat(r["date"]), n_dep)),
                   "factor_CL332": replay_factor(rows, lambda r, i=inst: cl332_charge(i, date.fromisoformat(r["date"]), n_dep)),
                   "deployed_usd": n_dep}
    res["M3"] = m3
    # M4 — the Kelly mean per fill with the deployed flat netted (report only)
    res["M4"] = {sid: {"fills": len(trades[sid]),
                       "flat_per_fill_bps": ((dep.get(sid) or {}).get("dial_at_deployed") or {}).get("per_fill_restatement_bps"),
                       "note": "evidence_sizing reads paper returns, which carry no flat term under either design"}
                 for sid in LIVE}
    ident = world_identity(seed)
    res["identity"] = ident
    res["W4"], res["W5"] = ident["W4"], ident["W5"]
    return res


def containment_worlds(seed: int, paper: float, n_worlds: int = N_WORLDS) -> dict:
    """W2 and W3 over seeded worlds; reads no store, so a test can run it."""
    res: dict = {}
    rng = random.Random(seed)
    counts = {"CURRENT": 0, "G10": 0, "CL332": 0}
    w2, binding, cl332_fail_where_flat_gt_rate, flat_gt_rate = True, 0, 0, 0
    for _ in range(n_worlds):
        inst = rng.choice(sorted(LIVE.values()))
        n = math.exp(rng.uniform(math.log(500.0), math.log(50_000.0)))
        ps = per_side(inst, n)
        block = {"dial_at_deployed": {"per_fill_restatement_bps": ps["flat"]}}
        charges = {"CURRENT": paper, "G10": g10_charge(inst, AS_OF, n), "CL332": cl332_charge(inst, AS_OF, n)}
        for name, c in charges.items():
            fills = FD.restate([c] * 30, block)
            if contain_cost(fills, round_trip_dial_bps=ps["all_in_rt"]).contained:
                counts[name] += 1
        if ps["flat"] > MATERIAL_BPS:
            binding += 1
            over = FD.restate([charges["CL332"]], block)[0] - ps["all_in"]
            if abs(over - ps["flat"]) > 1e-6:
                w2 = False
        if ps["flat"] > ps["rate"]:
            flat_gt_rate += 1
            fills = FD.restate([charges["CL332"]] * 30, block)
            if not contain_cost(fills, round_trip_dial_bps=ps["all_in_rt"]).contained:
                cl332_fail_where_flat_gt_rate += 1
    res["W2"] = w2 and binding > 0
    res["W3"] = counts["G10"] == n_worlds and cl332_fail_where_flat_gt_rate == flat_gt_rate and flat_gt_rate > 0
    res["W3_detail"] = {"worlds": n_worlds, "contained": counts, "binding_worlds": binding,
                        "flat_gt_rate_worlds": flat_gt_rate,
                        "cl332_failed_there": cl332_fail_where_flat_gt_rate, "margin": COST_MARGIN}
    return res


def grade(res):
    return {k: ("GREEN" if res.get(k) else "RED") for k in ("W1", "W2", "W3", "W4", "W5")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261020)
    ap.add_argument("--plant", default="", choices=["", "restate_dropped", "g10_fed_class_rate",
                                                     "identity_no_exit_charge"])
    a = ap.parse_args(argv)
    with planted(a.plant):
        res = world(a.seed)
    g = grade(res)
    body = {"gate": "mc_f95_paper_fx_notional", "seed": a.seed, "plant": a.plant or None,
            "head": subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True,
                                   text=True).stdout.strip(),
            "prereg_sha1": (OUT / "prereg_sha1.txt").read_text().strip(), "verdicts": g, "detail": res}
    name = f"{'plant_' + a.plant if a.plant else 'gate'}_seed{a.seed}.json"
    held = gate_report.write_record(json.dumps(body, indent=1, sort_keys=True, default=str), OUT / name)
    for k, v in g.items():
        print(f"{k}: {v}")
    print(f"plants run: {1 if a.plant else 0}; record: {held}")
    return 0 if all(v == "GREEN" for v in g.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
