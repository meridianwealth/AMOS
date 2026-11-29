r"""Planted-control test of an OPERATOR-CUE mode for the UU finder (CL-34, question 6).

    python scripts/mc_uu_cue.py [--reps 40] [--workers 48] [--artifact artifacts/mc_uu_cue.json]
    python scripts/mc_uu_cue.py --real [--artifact artifacts/mc_uu_cue_real.json]     (read-only, a LEAD only)

WHY (Hussain, 2026-10-07): "also see in cl34 if i can help it look by giving it cues as well in the uu finder so
we can validate what my eyes are seeing and break tests it by looking there if it hasnt already. for example if
i need to capture the top gainers i ask it that so it can then see if theres a shape there which we dont have".

WHAT A CUE IS. A CAUSAL conditioning set registered BEFORE the look: a selector that, at each rebalance bar t,
picks instruments from data at or before t only ("top decile by trailing 20-bar return AS OF t"); the finder
then reads the returns AFTER t. A cue says WHERE to look, never WHAT will be there — no direction, no mechanism.
"The coins that went up most this month", read from the same month, is an OUTCOME-selected set: hindsight. It is
refused STRUCTURALLY — the selector is re-run on the panel truncated at t and must return the same set (the
finder's own `assert_causal`, lifted from features to selectors).

THE READING (pre-registered segments): early = bars 1..3 after selection, late = bars 4..20. Each segment's mean
return over every (t, instrument) event, standardised by the instrument's own sd. The NULL re-runs the WHOLE
pipeline on residual-shuffled columns — selection included, because selection is a function of the past and a
null that kept the original events would test a different question. K = 199. Fire = Westfall-Young min-p over
the two segments <= 0.05. Attribution:
  every significant segment POSITIVE  -> continuation = `cross_sectional` (xs_momentum), in the vocabulary
  every significant segment NEGATIVE  -> reversal     = `stretch` (short-term reversal faded), in the vocabulary
  both significant, OPPOSITE signs    -> NONE: a path no single-shape template carries (a new-shape candidate)

WORLDS (U = 40 instruments x T = 1,500 bars, iid resamples of the six real bases, selection every 5 bars):
  IID       nothing after selection                         -> right lead: none
  CONT      +0.06 sd a bar for bars 1..20 after a top pick  -> cross_sectional
  REV       -0.15 sd a bar for bars 1..3                    -> stretch
  HUMP      +0.15 sd bars 1..3, then -0.06 sd bars 4..20    -> NONE (not in the eleven)
PLANTS (must go RED)
  lookahead  the selector reads bars t+1..t+20: REFUSED by the truncation check; and, bypassed, its false lead
             rate on IID is reported to show what the refusal prevents
  shuffle    the HUMP panel's columns permuted before the reading: lead rate <= 5% + 3 SE
--amp scales every planted drift (the power curve needs amplitudes near the floor).
POWER COST OF MANY CUES: each cue is one trial (White 2000). From the HUMP and CONT z-scores, detection and NONE
power at Bonferroni alpha/m for m = 1, 5, 20, 100 cues — the price of an operator issuing many.

DETERMINISM: one seed per (world, rep); no clock.
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.stats import norm

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import scripts.mc_uu_finder as F  # noqa: E402

U, T, L, STEP, TOPQ, EARLY, LATE = 40, 1500, 20, 5, 0.10, 3, 20
K = 199
WORLDS = ("IID", "CONT", "REV", "HUMP")
_BASES = None


class LookAhead(ValueError):
    pass


def _bases():
    global _BASES
    if _BASES is None:
        _BASES = F.ps._bases()
    return _BASES


# ---------------------------------------------------------------- cues
def top_gainers(R, t, lookback=L, q=TOPQ):
    """CAUSAL: trailing `lookback`-bar return ending AT t (bars t-lookback+1..t)."""
    if t + 1 > R.shape[0] or t - lookback + 1 < 0:
        return None
    s = R[t - lookback + 1:t + 1].sum(0); k = max(1, int(round(q * R.shape[1])))
    out = np.zeros(R.shape[1], bool); out[np.argsort(-s)[:k]] = True; return out


def lookahead_gainers(R, t, lookback=L, q=TOPQ):
    """OUTCOME-SELECTED: 'the ones that went up most' over the NEXT `lookback` bars — hindsight."""
    if t + 1 + lookback > R.shape[0]:
        return None
    s = R[t + 1:t + 1 + lookback].sum(0); k = max(1, int(round(q * R.shape[1])))
    out = np.zeros(R.shape[1], bool); out[np.argsort(-s)[:k]] = True; return out


def assert_causal_cue(cue, R, checks=(300, 700, 1100)):
    """The selection at t must equal the selection made from the panel TRUNCATED at t."""
    for t in checks:
        full = cue(R, t); cut = cue(R[:t + 1], t)
        if cut is None or full is None or not np.array_equal(full, cut):
            raise LookAhead(f"cue {cue.__name__!r} REFUSED: its selection at t={t} changes (or cannot be made) when "
                            "the bars after t are removed — an outcome-selected set is hindsight, not a cue")
    return True


def events(R, cue):
    ts = list(range(L - 1, R.shape[0] - LATE - 1, STEP)); ev = []
    for t in ts:
        s = cue(R, t)
        if s is not None:
            for i in np.flatnonzero(s):
                ev.append((t, i))
    return ev


def reading(R, cue, sd):
    ev = events(R, cue)
    if not ev:
        return 0.0, 0.0, 0
    e = np.array([R[t + 1:t + 1 + EARLY, i].mean() / sd[i] for t, i in ev])
    l_ = np.array([R[t + 1 + EARLY:t + 1 + LATE, i].mean() / sd[i] for t, i in ev])
    return float(e.mean()), float(l_.mean()), len(ev)


def cue_test(R, cue, rng, draws=K):
    sd = R.std(0) + 1e-12
    se, sl, n = reading(R, cue, sd)
    null = np.empty((draws, 2))
    for k in range(draws):
        Rs = np.column_stack([F.residual_shuffle(R[:, j], rng) for j in range(R.shape[1])])
        # each panel standardised by ITS OWN sd: the residual shuffle re-pairs z with the vol path and inflates the
        # resample's variance, so scaling the null by the OBSERVED sd made the test ~16x conservative (measured:
        # size 0.3% at a nominal 5% on 300 iid panels; 5.3% with a plain permutation) — kept on record
        a, b, _ = reading(Rs, cue, Rs.std(0) + 1e-12); null[k] = (a, b)
    c = np.median(null, 0); obs = np.abs(np.array([se, sl]) - c); nul = np.abs(null - c)
    p = (1 + (nul >= obs).sum(0)) / (draws + 1)
    ranks = (nul[None, :, :] >= nul[:, None, :]).sum(1) / draws
    p_wy = float((1 + (ranks.min(1) <= p.min()).sum()) / (draws + 1))
    z = (np.array([se, sl]) - null.mean(0)) / (null.std(0) + 1e-12)
    sig = [(s, pp) for s, pp in zip((se - c[0], sl - c[1]), p) if pp <= 0.05]
    if p_wy > 0.05:
        lead = "-"
    elif len(sig) == 2 and np.sign(sig[0][0]) != np.sign(sig[1][0]):
        lead = "NONE"
    elif sig and all(s > 0 for s, _ in sig):
        lead = "cross_sectional"
    elif sig and all(s < 0 for s, _ in sig):
        lead = "stretch"
    else:
        lead = "undetermined"
    return {"p_early": float(p[0]), "p_late": float(p[1]), "p_wy": p_wy, "z": z.tolist(), "lead": lead, "events": n,
            "early": se, "late": sl}


# ---------------------------------------------------------------- worlds
def panel(rng, name, amp=1.0):
    bases = _bases(); cols = []
    for _ in range(U):
        b = bases[rng.integers(0, len(bases))]; sig = float(b.std()) * float(np.exp(0.3 * rng.standard_normal()))
        r = rng.choice(b, T, replace=True); cols.append(r / r.std() * sig)
    R = np.column_stack(cols); sd = R.std(0)
    if name == "IID":
        return R
    for t in range(L - 1, T - LATE - 1, STEP):
        s = top_gainers(R, t)
        for i in np.flatnonzero(s):
            if name == "CONT":
                R[t + 1:t + 1 + LATE, i] += amp * 0.06 * sd[i]
            elif name == "REV":
                R[t + 1:t + 1 + EARLY, i] -= amp * 0.15 * sd[i]
            elif name == "HUMP":
                R[t + 1:t + 1 + EARLY, i] += amp * 0.15 * sd[i]; R[t + 1 + EARLY:t + 1 + LATE, i] -= amp * 0.06 * sd[i]
    return R


def run_cell(args):
    name, k, seed, mode, amp = args
    rng = np.random.default_rng([seed, WORLDS.index(name), k, {"honest": 0, "shuffle": 1, "lookahead": 2}[mode]])
    R = panel(rng, name, amp)
    if mode == "shuffle":
        R = np.column_stack([R[rng.permutation(T), j] for j in range(U)])
    cue = lookahead_gainers if mode == "lookahead" else top_gainers
    refused = None
    try:
        assert_causal_cue(cue, R)
    except LookAhead as ex:
        refused = str(ex)
    out = cue_test(R, cue, rng)     # bypassed for the look-ahead plant: what the refusal PREVENTS
    out.update({"world": name, "rep": k, "mode": mode, "refused": refused})
    return out


def power_table(rows):
    out = {}
    for w in ("HUMP", "CONT"):
        Z = np.array([x["z"] for x in rows if x["world"] == w and x["mode"] == "honest"])
        if not len(Z):
            continue
        out[w] = {}
        for m in (1, 5, 20, 100):
            zs = norm.ppf(1 - 0.05 / (2 * 2 * m)); zi = norm.ppf(1 - 0.05 / (2 * m))
            det = float(np.mean(np.abs(Z).max(1) > zs))
            none = float(np.mean((np.abs(Z[:, 0]) > zi) & (np.abs(Z[:, 1]) > zi) & (np.sign(Z[:, 0]) != np.sign(Z[:, 1]))))
            out[w][m] = {"detect": det, "none": none}
    return out


def real_run(seed, min_bars=1500):
    """Read-only: crypto daily series in the cache, aligned on their last `min_bars` common dates."""
    series = {}
    for p in sorted(glob.glob(str(F.ps.REPO / "data" / "cache" / "*_CC_daily.csv"))):
        rows = [l.split(",") for l in Path(p).read_text(encoding="utf-8").splitlines()[1:] if l]
        d = {a[0]: float(a[1]) for a in rows if len(a) > 1 and a[1] and float(a[1]) > 0}
        if len(d) >= min_bars + 1:
            series[os.path.basename(p).replace("_daily.csv", "")] = d
    # dates present in >= 80% of the long series; the last min_bars+1 of them; keep series covering >= 98% of those
    # dates, a missing close carried forward (a zero return, stated). The first draft required every date in every
    # series and kept THREE instruments — a top decile of one; kept on record.
    from collections import Counter
    cnt = Counter(x for d in series.values() for x in d)
    dates = sorted(x for x, c in cnt.items() if c >= 0.8 * len(series))[-(min_bars + 1):]
    keep = {k: d for k, d in series.items() if sum(x in d for x in dates) >= 0.98 * len(dates)}
    for k, d in keep.items():
        last = None
        for x in dates:
            if x in d:
                last = d[x]
            elif last is not None:
                d[x] = last
        first = next(d[x] for x in dates if x in d)
        for x in dates:
            d.setdefault(x, first)
    names = sorted(keep)
    px = np.array([[keep[n][x] for n in names] for x in dates])
    R = np.diff(np.log(px), axis=0)
    R = np.clip(R, -0.5, 0.5)
    rng = np.random.default_rng([seed, 99])
    assert_causal_cue(top_gainers, R)
    res = cue_test(R, top_gainers, rng, draws=499)
    res.update({"instruments": len(names), "bars": R.shape[0], "first": dates[1], "last": dates[-1],
                "names": names, "status": "LEAD ONLY — never a strategy; survivors-only universe"})
    return res


def main(argv=None) -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=40)
    ap.add_argument("--seed", type=int, default=20261007)
    ap.add_argument("--workers", type=int, default=48)
    ap.add_argument("--real", action="store_true")
    ap.add_argument("--amp", type=float, default=1.0)
    ap.add_argument("--artifact", default=None)
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    if a.real:
        res = real_run(a.seed)
        print(json.dumps({k: v for k, v in res.items() if k != "names"}, indent=1))
        if a.artifact:
            Path(a.artifact).write_text(json.dumps(res, indent=2), encoding="utf-8")
        return 0
    jobs = [(w, k, a.seed, "honest", a.amp) for w in WORLDS for k in range(a.reps)]
    jobs += [("HUMP", k, a.seed, "shuffle", a.amp) for k in range(a.reps)]
    jobs += [("IID", k, a.seed, "lookahead", a.amp) for k in range(a.reps)]
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        rows = list(ex.map(run_cell, jobs))
    res = {}
    for w in WORLDS:
        R_ = [x for x in rows if x["world"] == w and x["mode"] == "honest"]
        leads = [x["lead"] for x in R_]
        res[w] = {l: leads.count(l) / len(leads) for l in sorted(set(leads))}
    print(f"CUE MODE — lead shares per world (honest, top-decile 20-bar gainers, every 5 bars, amplitude x{a.amp})")
    for w, d in res.items():
        print(f"  {w:5s} " + "  ".join(f"{k} {v*100:.0f}%" for k, v in d.items()))
    sh = [x for x in rows if x["mode"] == "shuffle"]; n = len(sh)
    sh_rate = float(np.mean([x["lead"] != "-" for x in sh])); bar = 0.05 + 3 * math.sqrt(0.05 * 0.95 / n)
    la = [x for x in rows if x["mode"] == "lookahead"]
    la_refused = float(np.mean([x["refused"] is not None for x in la])); la_false = float(np.mean([x["lead"] != "-" for x in la]))
    honest_refused = float(np.mean([x["refused"] is not None for x in rows if x["mode"] == "honest"]))
    print(f"\nPLANT shuffle (HUMP, columns permuted): any lead {sh_rate*100:.1f}% against {bar*100:.1f}% -> " + ("RED" if sh_rate <= bar else "GREEN: FIX THE HARNESS"))
    print(f"PLANT lookahead (IID): refused {la_refused*100:.0f}% of cells -> " + ("RED" if la_refused == 1.0 else "GREEN: FIX THE HARNESS")
          + f"; had it run, false lead rate {la_false*100:.0f}%  (honest cue refused in {honest_refused*100:.0f}% of cells — must be 0)")
    pw = power_table(rows)
    print("\nPOWER vs number of cues m (Bonferroni over m cues, two segments each)")
    for w, d in pw.items():
        print(f"  {w:5s} " + "  ".join(f"m={m}: detect {v['detect']*100:.0f}% NONE {v['none']*100:.0f}%" for m, v in d.items()))
    payload = {"seed": a.seed, "reps": a.reps, "K": K, "amp": a.amp, "results": res, "plant_shuffle": {"rate": sh_rate, "bar": bar},
               "plant_lookahead": {"refused": la_refused, "false_lead_if_run": la_false, "honest_refused": honest_refused},
               "power": pw}
    if a.artifact:
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(a.artifact).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        print(f"artifact: {a.artifact}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
