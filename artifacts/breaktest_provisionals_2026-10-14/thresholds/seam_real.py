"""Sweep SEAM_MIN_BARS on the REAL cache, read-only. Loads every input once
(unlocked read: pair_lock patched to a no-op so no .rwlock file is created),
pickles to scratch, then reproduces measure_cl243_split_window.measure /
summarise per value and lag with the constant patched in-process."""
import contextlib, json, os, pickle, sys, time, collections, math
from multiprocessing import Pool

REPO = r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"
OUT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, REPO)
from adaptive_apex.data_vendors import market_data as md
import adaptive_apex.data_vendors.split_records as srm
from adaptive_apex.series import split_adjust as sa

md.pair_lock = lambda p, **k: contextlib.nullcontext()
import scripts.measure_cl243_split_window as M

VALUES = (1, 2, 3, 4, 5, 7, 10)
PK = os.path.join(OUT, "real_inputs.pkl")


def load():
    if os.path.exists(PK):
        return pickle.load(open(PK, "rb"))
    items = []
    for p in sorted(md.CACHE.glob("*_US_*.csv")):
        iv = p.stem.rsplit("_", 1)[-1]
        if iv not in ("1h", "15m"):
            continue
        sym = p.stem[: -len(iv) - 1].rsplit("_", 1)[0] + ".US"
        _st, recs = srm.records_for(sym)
        if not recs:
            continue
        s = M._raw(p)
        if not s:
            continue
        wit = srm.adjusted_daily_witness(sym, s) or {}
        items.append((sym, iv, s, wit, sorted(recs, key=lambda r: r.effective_date)))
    pickle.dump(items, open(PK, "wb"))
    return items


SEAMLOG = []
_orig_seam = sa.witness_shift_at_seam


def _logged(dates, px, witness, seam):
    r = _orig_seam(dates, px, witness, seam)
    SEAMLOG.append(None if r is None else (r[1], r[2]))
    return r


def measure(items, lag, days=M.DAYS):
    rows = []
    for sym, iv, s, wit, recs in items:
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
            for n in range(1, min(days, len(after)) + 1):
                asof = after[n - 1]
                wend = after[n - 1 - lag] if n - 1 - lag >= 0 else prior[-1]
                SEAMLOG.clear()
                a = sa.adjust(sym, [(d, v) for d, v in s if d[:10] <= asof], recs,
                              witness={d: v for d, v in wit.items() if d <= wend})
                r = a.readings[k]
                seq.append([n, r.verdict, r.by, r.bar, list(SEAMLOG)])
            rows.append({"symbol": sym, "interval": iv, "date": rec.effective_date,
                         "ratio": round(1 / rec.factor, 6), "final": fr.verdict,
                         "final_bar": fr.bar, "seq": seq})
    return rows


def job(args):
    v, lag = args
    sa.SEAM_MIN_BARS = v
    sa.witness_shift_at_seam = _logged
    items = load()
    t = time.time()
    rows = measure(items, lag)
    summ = M.summarise([{**r, "seq": [x[:4] for x in r["seq"]]} for r in rows])
    return v, lag, summ, rows, time.time() - t


if __name__ == "__main__":
    items = load()
    print("series", len(items), flush=True)
    jobs = [(v, lag) for v in VALUES for lag in (0, 1, 2)]
    if len(sys.argv) > 1:
        jobs = [(int(sys.argv[1]), int(sys.argv[2]))]
    res = {}
    with Pool(min(len(jobs), 12)) as pool:
        for v, lag, summ, rows, dt in pool.imap_unordered(job, jobs):
            print(v, lag, round(dt), json.dumps({k: summ[k] for k in
                  ("final_applied_record_days", "held_days_on_records_never_applied")}),
                  "corr", len(summ["corruptions"]), flush=True)
            res[f"{v}_{lag}"] = {"summary": summ, "rows": rows}
    json.dump(res, open(os.path.join(OUT, "seam_real_%s.json" % ("all" if len(sys.argv) == 1 else "one")), "w"))
