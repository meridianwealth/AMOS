"""R-CL990-1 step 1 (F118, session A7): each cure option for the BREACHED budgeted gates, broken on the verdict store.

Read-only; prints, writes nothing.   py -3.14 research/measure_rcl990_1_options.py [--run-on 2026-11-30]

Per BREACHED gate (the shipped reader, adaptive_apex/health/gate_budgets.py), from the live gate_verdicts.jsonl:
  * finished runs (GREEN/RED) on or after the first breach: n, min, median, max seconds;
  * O2 (984 as written, re-measured): 3 x the fastest finished run since the breach, a LOWER bound on what a solo
    re-measure gives, and how many of the finished-after runs it would have cut off;
  * O3 (from the record): the highest finished run since the breach, and its ratio to the current budget;
  * the gate-hours a budget costs per selection at O2's figure, against today's budget;
  * O4 (the work grew): the fastest finished run per gate digest, oldest digest first, to show whether the
    slowdown arrived with a change of the gate's own file or on an unchanged one.
"""
import os
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from adaptive_apex.governance import release_gates as rg  # noqa: E402
from adaptive_apex.health import gate_budgets as gb  # noqa: E402

LIVE = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"


def main(argv):
    run_on = argv[argv.index("--run-on") + 1] if "--run-on" in argv else "2026-11-30"
    src = (ROOT / gb.GATES_REL).read_text(encoding="utf-8")
    es = gb.entries(rg.GATE_BUDGETS_S, src, rg.GATE_BUDGETS_MEASURED_ON)
    rows = gb.load_rows(os.path.join(LIVE, gb.RECORD_REL))
    readings, _ = gb.read(es, rows, run_on)
    print("gate\tbudget\tmeasured\tfirstTO\tTO\tfin_after_n\tmin\tmed\tmax\tO2=3xmin\tO2_cuts\tO3=max/budget\tO2_h_per_sel")
    for r in sorted((x for x in readings if x.state == gb.BREACHED), key=lambda x: -x.hours):
        e = r.entry
        fin = sorted(float(x["seconds"]) for x in rows
                     if x.get("gate") == e.gate and x.get("verdict") in gb.FINISHED and x.get("seconds") is not None
                     and r.first <= gb._day(x) <= run_on)
        if fin:
            o2 = 3 * fin[0]
            cuts = sum(1 for s in fin if s > o2)
            line = (len(fin), round(fin[0]), round(statistics.median(fin)), round(fin[-1]), round(o2), cuts,
                    round(fin[-1] / e.budget, 2), round(o2 / 3600, 2))
        else:
            line = (0, "-", "-", "-", "-", "-", "-", "-")
        print("\t".join(str(x) for x in (e.gate[8:-3], e.budget, e.measured, r.first, r.timeouts) + line))
    print()
    print("O4: fastest finished run per gate digest, in order of first appearance (since the entry's recorded date)")
    for r in sorted((x for x in readings if x.state == gb.BREACHED), key=lambda x: -x.hours):
        e = r.entry
        seen = {}
        for x in rows:
            if (x.get("gate") == e.gate and x.get("verdict") in gb.FINISHED and x.get("seconds") is not None
                    and e.recorded_on <= gb._day(x) <= run_on):
                d = str(x.get("gate_digest"))[:8]
                first, best = seen.get(d, (gb._day(x), float(x["seconds"])))
                seen[d] = (min(first, gb._day(x)), min(best, float(x["seconds"])))
        parts = [f"{d} from {f}: {round(b)} s" for d, (f, b) in sorted(seen.items(), key=lambda kv: kv[1][0])]
        print(f"  {e.gate[8:-3]}: " + "; ".join(parts))


if __name__ == "__main__":
    main(sys.argv[1:])
