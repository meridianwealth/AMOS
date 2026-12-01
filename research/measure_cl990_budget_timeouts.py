"""CL-990 measurement (F118, session A7): every BUDGETED gate's verdicts read against its declared budget.

Read-only. Prints to stdout and writes nothing (record_writers refuses a research script that writes).

    py -3.14 research/measure_cl990_budget_timeouts.py [PATH_TO_gate_verdicts.jsonl] [--since YYYY-MM-DD]

For each entry of `release_gates.GATE_BUDGETS_S`, from the live `data/governance/gate_verdicts.jsonl`:
  * runs by verdict since --since (default the budget's own recorded date);
  * TIMEOUT count, hours spent in TIMEOUT rows, first and last TIMEOUT day;
  * GREEN/RED (a verdict that FINISHED) seconds: n, median, max, and max as a share of the budget;
  * inputs (gate_digest + closure_digest) that timed out and never finished on the same inputs.
A budget "holds" while no finished run comes near it and nothing times out; CL-423 (C)'s own rule
is that the first TIMEOUT under a three-times budget re-opens CL-423.
"""
import collections
import json
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from adaptive_apex.governance import release_gates as rg  # noqa: E402

LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\data\governance\gate_verdicts.jsonl")


def recorded_dates():
    """the date each budget entry's comment records, read from the source line (the dict carries none)"""
    out = {}
    src = (ROOT / "adaptive_apex/governance/release_gates.py").read_text(encoding="utf-8")
    for m in re.finditer(r'"(scripts/[^"]+\.py)":\s*(\d+),\s*#\s*measured ([\d.]+) s, recorded (\d{4}-\d\d-\d\d)', src):
        out[m.group(1)] = (float(m.group(3)), m.group(4))
    return out


def main(argv):
    path = LIVE
    since = None
    args = list(argv)
    if "--since" in args:
        i = args.index("--since")
        since = args[i + 1]
        del args[i:i + 2]
    if args:
        path = Path(args[0])
    rec = recorded_dates()
    rows = collections.defaultdict(list)
    n_all = 0
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            n_all += 1
            if r.get("gate") in rg.GATE_BUDGETS_S:
                rows[r["gate"]].append(r)
    print(f"store {path}: {n_all} rows; budgeted entries {len(rg.GATE_BUDGETS_S)}")
    hdr = ("gate", "budget", "meas", "on", "runs", "TO", "TO_h", "firstTO", "lastTO", "fin_n", "fin_med", "fin_max",
           "max/bud", "TOinputs_never_fin")
    print("\t".join(hdr))
    tot_to = tot_h = 0
    never = []
    for g, budget in sorted(rg.GATE_BUDGETS_S.items()):
        meas, on = rec.get(g, (None, rg.GATE_BUDGETS_MEASURED_ON))
        lo = since or on
        rs = [r for r in rows.get(g, []) if str(r.get("on") or r.get("date") or "") >= lo]
        to = [r for r in rs if r.get("verdict") == rg.TIMEOUT]
        fin = [float(r["seconds"]) for r in rs if r.get("verdict") in (rg.GREEN, rg.RED) and r.get("seconds") is not None]
        key = lambda r: (r.get("gate_digest"), r.get("closure_digest"))  # noqa: E731
        fin_keys = {key(r) for r in rs if r.get("verdict") in (rg.GREEN, rg.RED)}
        to_keys = {key(r) for r in to}
        nf = len(to_keys - fin_keys)
        h = sum(float(r.get("seconds") or 0) for r in to) / 3600
        tot_to += len(to)
        tot_h += h
        days = sorted(str(r.get("on") or r.get("date")) for r in to)
        if to and not fin:
            never.append(g)
        print("\t".join(str(x) for x in (
            g.replace("scripts/", ""), budget, meas, on, len(rs), len(to), round(h, 1),
            days[0] if days else "-", days[-1] if days else "-", len(fin),
            round(statistics.median(fin), 1) if fin else "-", round(max(fin), 1) if fin else "-",
            round(max(fin) / budget, 2) if fin else "-", f"{nf}/{len(to_keys)}")))
    print(f"TOTAL TIMEOUT rows {tot_to}, {round(tot_h, 1)} h")
    print("timed out and never finished in the window:", ", ".join(x.replace("scripts/", "") for x in never) or "none")
    # by source and side, for the timeouts
    c = collections.Counter()
    for g in rg.GATE_BUDGETS_S:
        meas, on = rec.get(g, (None, rg.GATE_BUDGETS_MEASURED_ON))
        for r in rows.get(g, []):
            if r.get("verdict") == rg.TIMEOUT and str(r.get("on") or r.get("date") or "") >= (since or on):
                c[(r.get("source"), r.get("side"))] += 1
    print("TIMEOUT rows by (source, side):", dict(c))
    # SLOWED or LOADED: the FASTEST finished run before and after the first TIMEOUT. Load can stretch a median;
    # a fastest run several times its old value on the same gate file says the gate's own work grew.
    print("gate\tfirstTO\tfin_before_n\tmin_before\tfin_after_n\tmin_after\tmin_after/measured\tsame_gate_digest_min_before/after")
    for g in sorted(rg.GATE_BUDGETS_S):
        meas, on = rec.get(g, (None, rg.GATE_BUDGETS_MEASURED_ON))
        rs = [r for r in rows.get(g, []) if str(r.get("on") or r.get("date") or "") >= (since or on)]
        to = sorted(str(r.get("on") or r.get("date")) for r in rs if r.get("verdict") == rg.TIMEOUT)
        if not to:
            continue
        first = to[0]
        fin = [r for r in rs if r.get("verdict") in (rg.GREEN, rg.RED) and r.get("seconds") is not None]
        b = [r for r in fin if str(r.get("on") or r.get("date")) < first]
        a = [r for r in fin if str(r.get("on") or r.get("date")) >= first]
        same = "-"
        digs = {r.get("gate_digest") for r in b} & {r.get("gate_digest") for r in a}
        if digs:
            d = sorted(digs)[0]
            same = (f"{d[:8]}: {round(min(float(r['seconds']) for r in b if r.get('gate_digest') == d))}"
                    f"/{round(min(float(r['seconds']) for r in a if r.get('gate_digest') == d))}")
        mb = round(min(float(r["seconds"]) for r in b)) if b else "-"
        ma = round(min(float(r["seconds"]) for r in a)) if a else "-"
        print("\t".join(str(x) for x in (g.replace("scripts/", ""), first, len(b), mb, len(a), ma,
                                          round(ma / meas, 2) if a and meas else "-", same)))


if __name__ == "__main__":
    main(sys.argv[1:])
