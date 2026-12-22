"""CL-1552 store leg (FIX_DRILL step 10), read-only on the live cache, LOCATED_STEP on: for every
live intraday series with split records and a witness, every record's reading under round 5d's
stale-close identity WIDE (as built) and NARROW (the session before's last print). Reported: the
records whose reading differs; for each record the narrow rule newly applies by the step, the step
left at its placed bar on the SERVED series (|step| against WITNESS_TOL x |e|, as gate 3's C1
reads a seam) and the bars served; every record HEAD (step off) decides, whether either variant
moves it. argv: out json."""
import json, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "research" / "cl1552"))
from adaptive_apex.data_vendors import market_data as md, split_records as sr  # noqa: E402
from adaptive_apex.series import split_adjust as sa  # noqa: E402
import narrow  # noqa: E402
md.CACHE = LIVE / "data" / "cache"
sr.SPLITS_DIR = md.CACHE / "splits"


def seam(a, w, bar, e):
    last = {}
    for t, v in a.series:
        last[t[:10]] = v
    days = sorted(x for x in last if (w.get(x) or 0) > 0)
    i = days.index(bar[:10])
    st = math.log(last[days[i]] / w[days[i]]) - math.log(last[days[i - 1]] / w[days[i - 1]])
    return st, abs(st) > sa.WITNESS_TOL * abs(e)


rows, moved, n = [], [], 0
count = {"records": 0, "step_applied_wide": 0, "step_applied_narrow": 0, "differ": 0}
for sp in sorted(sr.SPLITS_DIR.glob("*_splits.csv")):
    safe = sp.name[:-len("_splits.csv")]
    sym = safe[: safe.rfind("_")] + "." + safe[safe.rfind("_") + 1:]
    if not sr.applies_to(sym):
        continue
    _, recs = sr.records_for(sym)
    if not recs:
        continue
    for iv in ("1h", "15m"):
        p = md.CACHE / f"{safe}_{iv}.csv"
        if not p.exists():
            continue
        raw = md._read_cached(p, lambda rr: [(x["date"], float(x["value"])) for x in rr])
        w = sr.adjusted_daily_witness(sym, raw)
        if not raw or not w:
            continue
        n += 1
        h = sa.adjust(sym, raw, recs, witness=w, located_step=False)
        narrow.use("wide"); aw = sa.adjust(sym, raw, recs, witness=w, located_step=True)
        narrow.use("narrow"); an = sa.adjust(sym, raw, recs, witness=w, located_step=True)
        narrow.use("wide")
        for hr, rw, rn in zip(h.readings, aw.readings, an.readings):
            count["records"] += 1
            sw = rw.by == sa.BY_WITNESS_STEP and rw.verdict == sa.APPLIED
            sn = rn.by == sa.BY_WITNESS_STEP and rn.verdict == sa.APPLIED
            count["step_applied_wide"] += sw
            count["step_applied_narrow"] += sn
            if not sa._consulted(hr):
                for tag, r in (("wide", rw), ("narrow", rn)):
                    if (hr.verdict, hr.bar) != (r.verdict, r.bar):
                        moved.append([sym, iv, hr.effective_date, tag, hr.verdict, r.verdict])
            if (rw.verdict, rw.bar, rw.by) == (rn.verdict, rn.bar, rn.by):
                continue
            count["differ"] += 1
            e = math.log(next(x for x in recs if x.effective_date == rn.effective_date).factor)
            row = {"series": f"{sym} {iv}", "record": rn.effective_date, "factor": round(math.exp(e), 6),
                   "head": [hr.verdict, hr.by, hr.bar], "wide": [rw.verdict, rw.by, rw.bar],
                   "narrow": [rn.verdict, rn.by, rn.bar],
                   "served_wide": len(aw.series), "served_narrow": len(an.series)}
            if sn:
                st, left = seam(an, w, rn.bar, e)
                row["narrow_step_at_bar"] = round(st, 6)
                row["narrow_seam_left"] = left
            rows.append(row)
out = {"series": n, "count": count, "moved_vs_head": moved, "differ": rows}
from adaptive_apex.governance.gate_report import write_record  # noqa: E402
write_record(json.dumps(out, indent=1, default=str) + "\n", sys.argv[1])
print(json.dumps({"series": n, "count": count, "moved": len(moved)}))
for r in rows:
    print(r)
