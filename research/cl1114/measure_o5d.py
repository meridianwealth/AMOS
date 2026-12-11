"""CL-1114 step 1 for round 5 (A7, 2026-12-11; section 22): the candidate (o5d, from make_o5d.py)
`research/cl1114/o5d_candidate_split_adjust.py` (built by make_o5d.py from the O2''' candidate; was: make_o3.py from the
O2'' draft) against HEAD's `series/split_adjust.py`, on the LIVE cache,
read-only. Every intraday (1h, 15m) series with records and a witness, every
record in span: (1) the FULL series - verdicts and bars compared; (2) as of
each of its first DAYS trading days with the witness lagging 0, 1, 2 days
(scripts/measure_cl243_split_window.py's method, its summarise() reused,
widened from .US to every symbol split records apply to).
argv: live repo root, out json."""
import json, math, sys, pathlib, importlib.util
here = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(here)); sys.path.insert(0, str(here / "scripts"))
root = pathlib.Path(sys.argv[1])
from adaptive_apex.data_vendors import market_data as md, split_records as sr
md.CACHE = root / "data" / "cache"; sr.SPLITS_DIR = md.CACHE / "splits"
import measure_cl243_split_window as m243
from adaptive_apex.series import split_adjust as HEAD
spec = importlib.util.spec_from_file_location("o3", here / "research/cl1114/o5d_candidate_split_adjust.py")
O3 = importlib.util.module_from_spec(spec); sys.modules["o3"] = O3; spec.loader.exec_module(O3)
DAYS = m243.DAYS
series = []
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
        if p.exists():
            s = m243._raw(p)
            w = sr.adjusted_daily_witness(sym, s) if s else None
            if s and w:
                series.append((sym, iv, s, w, sorted(recs, key=lambda r: r.effective_date)))
out = {"series": len(series), "full": {"moved": [], "applied_by_step": []}, "asof": {}}
for sym, iv, s, w, recs in series:
    a, b = HEAD.adjust(sym, s, recs, witness=w), O3.adjust(sym, s, recs, witness=w)
    for ra, rb in zip(a.readings, b.readings):
        if (ra.verdict, ra.bar) != (rb.verdict, rb.bar):
            row = [sym, iv, ra.effective_date, ra.verdict, ra.by, ra.bar, rb.verdict, rb.by, rb.bar]
            (out["full"]["applied_by_step"] if rb.by == O3.BY_WITNESS_STEP and rb.verdict == "APPLIED"
             else out["full"]["moved"]).append(row)
def asof(sa, lag):
    rows = []
    for sym, iv, s, wit, recs in series:
        sdays = sorted({d[:10] for d, _ in s})
        full = sa.adjust(sym, s, recs, witness=wit)
        for k, rec in enumerate(recs):
            fr = full.readings[k]
            if fr.verdict == sa.OUTSIDE:
                continue
            after = [d for d in sdays if d >= rec.effective_date]
            prior = [d for d in sdays if d < rec.effective_date]
            if not after or not prior:
                continue
            seq = []
            for n in range(1, min(DAYS, len(after)) + 1):
                asof_d = after[n - 1]
                wend = after[n - 1 - lag] if n - 1 - lag >= 0 else prior[-1]
                r = sa.adjust(sym, [(d, v) for d, v in s if d[:10] <= asof_d], recs,
                              witness={d: v for d, v in wit.items() if d <= wend}).readings[k]
                seq.append([n, r.verdict, r.by, r.bar])
            rows.append({"symbol": sym, "interval": iv, "date": rec.effective_date,
                         "ratio": round(1 / rec.factor, 6), "final": fr.verdict,
                         "final_by": fr.by, "final_bar": fr.bar, "seq": seq})
    return rows
for lag in (0, 1, 2):
    for name, sa in (("head", HEAD), ("o3", O3)):
        out["asof"][f"{name}_lag{lag}"] = m243.summarise(asof(sa, lag))
        print(name, lag, json.dumps(out["asof"][f"{name}_lag{lag}"])[:600], flush=True)
print("full moved", len(out["full"]["moved"]), "applied_by_step", len(out["full"]["applied_by_step"]))
from adaptive_apex.governance.gate_report import write_record
write_record(json.dumps(out, indent=1), sys.argv[2])
