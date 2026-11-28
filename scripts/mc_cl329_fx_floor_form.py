r"""MC gate for CL-329: creation's fx commission FLOOR is the registry's MINIMUM form.

Pre-registered in `artifacts/mc_cl329_fx_floor_form/preregistration.md` (sha1 beside it).

    py -3.14 scripts/mc_cl329_fx_floor_form.py --seed 20261019
    py -3.14 scripts/mc_cl329_fx_floor_form.py --seed 7 --plant add_form

Invariants: W1 the creation floor equals the registry's own minimum-form resolution of the
same builder at every drawn cross and notional; W2 it never exceeds a REGISTERED cross's
figure on its minimum-form version at the same date; W3 before/after on the live judged rows
that carry the floor (charged cost unchanged where the floor did not bind; the binding count
reported); W4 no numeric commission literal in `cell_cost.py` (T1b). Plants: `add_form` (the
defect, W1 and W2 RED), `retyped_literal` (W4 RED). Nothing live is written; the record goes
through `gate_report.write_record`.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import random
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import gate_report  # noqa: E402
from adaptive_apex.research import cell_cost as CC  # noqa: E402
from adaptive_apex.execution import cost_registry as CR  # noqa: E402

R24 = {
    "red": [
        "--plant add_form: the floor built on the ADD form (rate plus USD 2.00 a side) - W1 RED (+0.40 bps), W2 RED",
        "--plant retyped_literal: a commission figure re-typed in cell_cost - W4 RED",
    ],
    "green": [
        "W1 the creation floor equals the registry's minimum-form resolution of its own builder, both legs, at every drawn cross and notional",
        "W2 the floor never exceeds a registered cross's minimum-form figure at the same notional and date",
        "W3 the live judged rows carrying the floor: charged cost unchanged where the floor did not bind; the binding count reported",
        "W4 cell_cost.py carries no numeric commission literal (the T1b rule)",
    ],
    "same_path": "the plants monkeypatch the floor function or the source text read by W4; the drawn crosses and notionals are the seed's",
    "seeds": {"fixed": [20261019, 7], "fresh": "1019, run once and recorded"},
}

OUT = REPO / "artifacts" / "mc_cl329_fx_floor_form"
CROSSES = ["CHFZAR.FOREX", "CHFSGD.FOREX", "MXNZAR.FOREX", "EURUSD.FOREX", "USDJPY.FOREX", "NOKSGD.FOREX",
           "AUDCAD.FOREX", "GBPJPY.FOREX"]
NOTIONALS = [1_000.0, 2_500.0, 5_000.0, 10_000.0, 20_000.0, 100_000.0, 1_000_000.0]
REGISTERED = ["CHFZAR.FOREX", "CHFSGD.FOREX", "MXNZAR.FOREX"]
LITERAL = re.compile(r"commission_(?:bps|flat_usd|min_usd)\s*=\s*\d")


def add_form_floor(symbol: str, day: date, notional_usd: float) -> float:
    """The DEFECT, verbatim: the builder's default ADD-form keywords."""
    reg = CR.CostRegistry()
    reg.register(CR.fx_cross_ibkr_interim(symbol, 0.0, effective_from=day, recorded_at=day))
    return sum(reg.resolve(instrument_id=symbol, venue_id="ibkr", account_class="retail_spot", side=s,
                           size_usd=float(notional_usd), as_of_timestamp=day, known_by=day).total_bps
               for s in ("BUY", "SELL_TO_CLOSE"))


def minimum_form_floor(symbol: str, day: date, notional_usd: float) -> float:
    reg = CR.CostRegistry()
    reg.register(CR.minimum_form(CR.fx_cross_ibkr_interim(symbol, 0.0, effective_from=day, recorded_at=day)))
    return sum(reg.resolve(instrument_id=symbol, venue_id="ibkr", account_class="retail_spot", side=s,
                           size_usd=float(notional_usd), as_of_timestamp=day, known_by=day).total_bps
               for s in ("BUY", "SELL_TO_CLOSE"))


@contextlib.contextmanager
def planted(plant: str):
    saved = {}
    try:
        if plant == "add_form":
            saved["f"] = CC._fx_commission_floor_bps
            CC._fx_commission_floor_bps = add_form_floor
        yield
    finally:
        if "f" in saved:
            CC._fx_commission_floor_bps = saved["f"]


def world(seed: int, plant: str) -> dict:
    rng = random.Random(seed)
    res = {"seed": seed, "plant": plant}
    day = date(2026, 10, 19)
    crosses = rng.sample(CROSSES, 5)
    notionals = rng.sample(NOTIONALS, 5)
    # W1
    w1, detail = True, {}
    for c in crosses:
        for n in notionals:
            got = CC._fx_commission_floor_bps(c, day, n)
            want = minimum_form_floor(c, day, n)
            detail[f"{c}@{n:.0f}"] = [round(got, 6), round(want, 6)]
            w1 = w1 and abs(got - want) < 1e-9
    res["W1"], res["W1_detail"] = w1, detail
    # W2: a registered cross on its minimum-form version, same date (on/after the restatement)
    reg = CR.build_default_registry()
    w2, d2 = True, {}
    for c in REGISTERED:
        for n in notionals:
            try:
                full = sum(reg.resolve(instrument_id=c, venue_id="ibkr", account_class="retail_spot", side=s,
                                       size_usd=n, as_of_timestamp=day, known_by=day).total_bps
                           for s in ("BUY", "SELL_TO_CLOSE"))
            except Exception as e:                   # an unregistered date: said, not hidden
                d2[f"{c}@{n:.0f}"] = f"UNRESOLVED: {type(e).__name__}"
                w2 = False
                continue
            got = CC._fx_commission_floor_bps(c, day, n)
            d2[f"{c}@{n:.0f}"] = [round(got, 6), round(full, 6)]
            w2 = w2 and got <= full + 1e-9
    res["W2"], res["W2_detail"] = w2, d2
    # W3: the live judged rows that carry the floor's text
    rows, moved, binding_before, binding_after = 0, [], 0, 0
    store = REPO / "data" / "loop_state" / "bg_failures.jsonl"
    if store.exists():
        for line in store.read_text(encoding="utf-8", errors="replace").splitlines():
            if "published fx commission" not in line:
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            rows += 1
            cost = r.get("cost") or {}
            charged = float(cost.get("round_trip_bps") or 0.0)
            n = float(cost.get("notional_usd") or CC.CREATION_NOTIONAL_USD)
            sym = str(r.get("instrument") or "FX.FOREX")
            before = add_form_floor(sym, day, n)
            after = CC._fx_commission_floor_bps(sym, day, n)
            if abs(charged - before) < 1e-6:
                binding_before += 1
            if abs(charged - after) < 1e-6:
                binding_after += 1
            # the floor did not bind before: the charged figure must not move under the new floor
            if charged > before + 1e-6 and after > charged + 1e-6:
                moved.append(r.get("instrument"))
    res["W3_detail"] = {"rows": rows, "binding_before": binding_before, "binding_after": binding_after, "moved": moved}
    res["W3"] = not moved
    # W4: no numeric commission literal in cell_cost (T1b)
    src = (REPO / "adaptive_apex" / "research" / "cell_cost.py").read_text(encoding="utf-8")
    if plant == "retyped_literal":
        src += "\n_FLOOR = fx_cross_ibkr_interim('X', 0.0, commission_flat_usd=2.00)\n"
    hits = LITERAL.findall(src)
    res["W4"], res["W4_detail"] = not hits, {"literals": len(hits)}
    return res


def grade(res):
    return {k: ("GREEN" if res.get(k) else "RED") for k in ("W1", "W2", "W3", "W4")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261019)
    ap.add_argument("--plant", default="", choices=["", "add_form", "retyped_literal"])
    ap.add_argument("--tag", default="", help="a record-name tag, e.g. before (the defect, pre-fix)")
    a = ap.parse_args(argv)
    with planted(a.plant):
        res = world(a.seed, a.plant)
    g = grade(res)
    body = {"gate": "mc_cl329_fx_floor_form", "seed": a.seed, "plant": a.plant or None, "tag": a.tag or None,
            "head": subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True,
                                   text=True).stdout.strip(),
            "prereg_sha1": (OUT / "prereg_sha1.txt").read_text().strip(), "verdicts": g, "detail": res}
    name = f"{a.tag + '_' if a.tag else ''}{'plant_' + a.plant if a.plant else 'gate'}_seed{a.seed}.json"
    held = gate_report.write_record(json.dumps(body, indent=1, sort_keys=True, default=str), OUT / name)
    for k, v in g.items():
        print(f"{k}: {v}")
    print(f"plants run: {1 if a.plant else 0}; record: {held}")
    return 0 if all(v == "GREEN" for v in g.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
