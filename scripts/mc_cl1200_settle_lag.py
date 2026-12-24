"""THE GATE FOR R-CL1200-1 — a per-class settle lag for R-TB-4's trusted prefix.

Pre-registered in `research/R-CL1200-1-finalisation-lag-four-steps.md` section 4
(commit d9a79991), and committed ALONE after it, before any scored run.

A deterministic replay: no randomness, no clock. It reads the live vintage
ledgers (`data/cache/vintages/*_daily.jsonl`) and their kept year blocks
read-only, walking each file's vintages backward from the live CSV with the
rules of `research/R-CL1200-gate/measure_finalisation_lag.py` run 4 (the three
`history_differs` kinds, back-adjustments at 1 bp, newborn bars only).

    py -3.14 scripts/mc_cl1200_settle_lag.py <cache_dir> [--out artifacts/mc_cl1200_settle_lag.json]

THE PROCEDURE UNDER TEST (section 3): per class, the post-close own-bar lags
(lo > 0) of the FIT half, split at their largest gap; L_c = the bulk's largest
hi, rounded up to the hour; fewer than MIN_REVISIONS gives UNMEASURED.

THE RULES SCORED on the SCORE half: R0 today (first vintage at or after the
close), R5 (first at or after close + L_c; R0 where UNMEASURED), R4 (first
post-close vintage whose value equals the previous post-close vintage's).
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import json
import math
import pathlib
import statistics
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.data_vendors import bar_completeness as bc  # noqa: E402
from adaptive_apex.runtime.session_calendar import (  # noqa: E402
    build_default_session_calendar,
)

CAL = build_default_session_calendar()
#: The audit's revision threshold (CL-1200's own figures), and the measure's.
BP = 1e-4
#: Pre-registered (section 3 step 4, chosen a priori): below it the largest
#: gap is undefined in practice.
MIN_REVISIONS = 10
#: Pre-registered C3 tolerance: EODHD's stated crypto/fx refresh (S1).
C3_HOURS = 4.0
#: Pre-registered: a bar is newborn if first seen within this of its close.
NEWBORN = dt.timedelta(days=4)
HISTORY_KINDS = ("BACK_ADJUSTED", "CORRECTED", "RESPANNED")


def klass(stem: str) -> str:
    for suf, k in (("_CC", "crypto"), ("_FOREX", "fx"), ("_LSE", "lse"),
                   ("_US", "us")):
        if stem.endswith(suf):
            return k
    return "other-equity"


def _parse(text: str) -> dict:
    out = {}
    for row in csv.reader(io.StringIO(text)):
        if len(row) < 2 or row[0] == "date":
            continue
        try:
            out[row[0]] = float(row[1])
        except ValueError:
            continue
    return out


def _utc(text):
    t = dt.datetime.fromisoformat(str(text))
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def _close(stem: str, day: str):
    head, _, tail = stem.rpartition("_")
    symbol = f"{head}.{tail}"
    d = dt.date.fromisoformat(day)
    venue = bc.venue_for(symbol)
    if venue is not None:
        c = bc.session_close_utc(venue, d, CAL)
        if c is not None:
            return c
        return dt.datetime.combine(d, dt.time(), dt.timezone.utc) + dt.timedelta(days=1)
    return None


def walk(cache: pathlib.Path, ledger: pathlib.Path):
    """Each recoverable vintage's (observed_at, {date: value}), oldest first."""
    stem = ledger.name[:-len("_daily.jsonl")]
    rows = []
    for line in ledger.read_text(encoding="utf-8").splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("observed_at"):
            rows.append(r)
    if not rows or not any(isinstance(r.get("kept"), dict)
                           and r["kept"].get("file") for r in rows):
        return None
    try:
        live = _parse((cache / f"{stem}_daily.csv").read_text(encoding="utf-8"))
    except OSError:
        return None
    if rows[-1].get("last") and rows[-1]["last"] not in live:
        return None
    values = [None] * len(rows)
    values[-1] = dict(live)
    for j in range(len(rows) - 2, -1, -1):
        nxt = rows[j + 1]
        last = rows[j].get("last") or "9999"
        base = {d: v for d, v in values[j + 1].items() if d <= last}
        if (nxt.get("change") or {}).get("kind") in HISTORY_KINDS:
            kept = nxt.get("kept")
            if not (isinstance(kept, dict) and kept.get("file")):
                break
            try:
                old = _parse((ledger.parent / kept["file"]).read_text(encoding="utf-8"))
            except OSError:
                break
            years = set(kept.get("years") or [])
            base = {d: v for d, v in base.items() if d[:4] not in years}
            base.update({d: v for d, v in old.items() if d <= last})
        values[j] = base
    known = [j for j in range(len(rows)) if values[j] is not None]
    return stem, [(_utc(rows[j]["observed_at"]), values[j]) for j in known]


def bars_of(stem: str, vint):
    """Newborn bars: close, final value, and post-close sightings with a flag
    saying whether the change INTO each sighting was a back-adjustment."""
    final = vint[-1][1]
    out = []
    dates = sorted({d for _, vals in vint for d in vals})
    for d in dates:
        if d not in final:
            continue
        close = _close(stem, d)
        if close is None:
            continue
        seen = [(t, vals) for t, vals in vint if d in vals]
        if len(seen) < 2 or seen[0][0] > close + NEWBORN:
            continue
        sights = []
        for i, (t, vals) in enumerate(seen):
            adj = False
            if i > 0:
                pt, pvals = seen[i - 1]
                prior = [p for p in sorted(pvals) if p < d]
                if prior and prior[-1] in vals and pvals[d]:
                    a, b = pvals[prior[-1]], vals[prior[-1]]
                    if a and b:
                        r_d, r_p = vals[d] / pvals[d], b / a
                        adj = abs(r_p - 1) > BP and abs(r_d - r_p) < BP
            sights.append((t, vals[d], adj))
        out.append({"stem": stem, "date": d, "close": close,
                    "final": final[d], "sights": sights})
    return out


def _differs(v, f):
    return abs(v - f) > BP * max(abs(f), 1e-12)


def revision_lags(bar):
    """(lo, hi) hours of the bar's last OWN post-close revision, or None."""
    s, f, c = bar["sights"], bar["final"], bar["close"]
    diff = [i for i, (t, v, _) in enumerate(s) if _differs(v, f)]
    if not diff:
        return None
    last = diff[-1]
    nxt = last + 1 if last + 1 < len(s) else None
    if nxt is not None and s[nxt][2]:
        return None                     # a back-adjustment: CL-1266's, not this
    lo = (s[last][0] - c).total_seconds() / 3600
    if lo <= 0:
        return None                     # an open-bar update, already withheld
    hi = (s[nxt][0] - c).total_seconds() / 3600 if nxt is not None else None
    return lo, hi


def fit(bars):
    """THE PROCEDURE. Returns (L_c or None, detail)."""
    lags = [x for x in (revision_lags(b) for b in bars) if x]
    if len(lags) < MIN_REVISIONS:
        return None, {"revisions": len(lags), "state": "UNMEASURED"}
    lags.sort()
    los = [lo for lo, _ in lags]
    gaps = [(los[i + 1] - los[i], i) for i in range(len(los) - 1)]
    g, at = max(gaps) if gaps else (0.0, len(los) - 1)
    bulk = lags[:at + 1]
    his = [hi for _, hi in bulk if hi is not None]
    edge = max(his) if his else max(lo for lo, _ in bulk)
    return float(math.ceil(edge)), {
        "revisions": len(lags), "bulk": len(bulk), "tail": len(lags) - len(bulk),
        "gap_h": round(g, 2), "bulk_lo_max_h": round(bulk[-1][0], 2),
        "state": "MEASURED"}


def consumed(bar, rule, lag):
    """(hours after close the bar is consumed, value consumed) or None."""
    c = bar["close"]
    post = [(t, v) for t, v, _ in bar["sights"] if t >= c]
    if rule == "R0" or (rule == "R5" and lag is None):
        pick = post[0] if post else None
    elif rule == "R5":
        pick = next(((t, v) for t, v in post if t >= c + dt.timedelta(hours=lag)), None)
    else:  # R4: two post-close sightings that agree
        pick = next(((post[i][0], post[i][1]) for i in range(1, len(post))
                     if not _differs(post[i][1], post[i - 1][1])), None)
    if pick is None:
        return None
    return (pick[0] - c).total_seconds() / 3600, pick[1]


def score(bars, lag):
    out = {}
    base = {id(b): consumed(b, "R0", None) for b in bars}
    for rule in ("R0", "R5", "R4"):
        n = rev = pending = 0
        sizes, defer = [], []
        for b in bars:
            got = consumed(b, rule, lag)
            if got is None:
                pending += 1
                continue
            n += 1
            h, v = got
            if _differs(v, b["final"]):
                rev += 1
                sizes.append(abs(v / b["final"] - 1) * 1e4 if b["final"] else 0.0)
            r0 = base[id(b)]
            if r0 is not None:
                defer.append(h - r0[0])
        out[rule] = {"consumed": n, "revised": rev,
                     "revised_share": round(rev / n, 4) if n else None,
                     "size_bp_median": round(statistics.median(sizes), 1) if sizes else None,
                     "size_bp_max": round(max(sizes), 1) if sizes else None,
                     "defer_h_median": round(statistics.median(defer), 2) if defer else None,
                     "not_yet_consumable": pending}
    return out


def split(bars, how, cut):
    if how == "fixed":
        return ([b for b in bars if b["close"] < cut],
                [b for b in bars if b["close"] >= cut])
    odd = [b for b in bars if int(b["date"][-2:]) % 2 == 1]
    even = [b for b in bars if int(b["date"][-2:]) % 2 == 0]
    return odd, even


def plant(bars, which):
    """Copies of the crypto bars with a planted vendor; the store is untouched."""
    out = []
    for b in bars:
        c, f = b["close"], b["final"]
        s = []
        for t, v, _ in b["sights"]:
            if t < c:
                s.append((t, v, False))
            elif which == "P1":
                s.append((t, f * 1.005 if t < c + dt.timedelta(hours=40) else f, False))
            else:
                s.append((t, f, False))
        out.append({**b, "sights": s})
    return out


def run(cache: pathlib.Path) -> dict:
    by = {}
    for ledger in sorted((cache / "vintages").glob("*_daily.jsonl")):
        w = walk(cache, ledger)
        if not w:
            continue
        stem, vint = w
        by.setdefault(klass(stem), []).extend(bars_of(stem, vint))
    res = {"classes": {}, "plants": {}}
    for k, bars in sorted(by.items()):
        closes = sorted(b["close"] for b in bars)
        cut = closes[len(closes) // 2] if closes else None
        row = {"bars": len(bars)}
        for how in ("fixed", "fresh"):
            f, s = split(bars, how, cut)
            lag, detail = fit(f)
            row[how] = {"L_h": lag, "fit": detail, "fit_bars": len(f),
                        "score_bars": len(s), "score": score(s, lag)}
        res["classes"][k] = row
    crypto = by.get("crypto", [])
    for p in ("P1", "P2"):
        lag, detail = fit(plant(crypto, p))
        res["plants"][p] = {"L_h": lag, "fit": detail}
    return res


def verdict(res: dict) -> dict:
    p1 = res["plants"]["P1"]["L_h"]
    p2 = res["plants"]["P2"]
    c1 = (p1 is not None and p1 > 40) and p2["L_h"] is None
    c2, c3, notes = True, True, []
    for k, row in res["classes"].items():
        lags = [row[h]["L_h"] for h in ("fixed", "fresh")]
        if any(x is None for x in lags):
            notes.append(f"{k}: UNMEASURED on a split; no lag is built for it")
            continue
        for h in ("fixed", "fresh"):
            sc = row[h]["score"]
            r0, r5 = sc["R0"]["revised_share"], sc["R5"]["revised_share"]
            if r0 is None or r5 is None or r5 > r0 / 2:
                c2 = False
                notes.append(f"{k} {h}: R5 {r5} against R0 {r0}")
        if abs(lags[0] - lags[1]) > C3_HOURS:
            c3 = False
            notes.append(f"{k}: L {lags[0]} h vs {lags[1]} h")
    v = "BLIND" if not c1 else ("GREEN" if c2 and c3 else "RED")
    return {"verdict": v, "C1": c1, "C2": c2, "C3": c3, "notes": notes}


def main(argv):
    # F140 / CL-1661: argparse positionals, so a bare run (as the release and promotion gate runner runs it)
    # exits 2 with its usage, which release_gates.read_run reads NEEDS_ARGS (CL-543), never an IndexError read RED
    import argparse
    ap = argparse.ArgumentParser(description="R-CL1200-1 gate, pre-registered at d9a79991")
    ap.add_argument("cache")
    ap.add_argument("--out")
    a = ap.parse_args(argv[1:])
    cache = pathlib.Path(a.cache)
    out = a.out
    res = run(cache)
    res.update(verdict(res))
    res["preregistration"] = "d9a79991"
    text = json.dumps(res, indent=1, default=str)
    print(text)
    if out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(text + "\n", out)
    return 0 if res["verdict"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
