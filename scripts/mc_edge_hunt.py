r"""Planted-control comparison of EDGE HUNTERS — the step before the screen: which
instrument, which shape and which candidate get a look at all, within a trial budget,
in a market where found edges decay and the universe is mostly noise.

    python scripts/mc_edge_hunt.py [--reps 40] [--budget 240] [--artifact artifacts/mc_edge_hunt.json]
    python scripts/mc_edge_hunt.py --plant coin-bandit     (must go RED: a bandit fed a coin cannot beat uniform)
    python scripts/mc_edge_hunt.py --plant shuffle-truth   (must go RED: finds collapse to the false-pass rate)

WHY (Hussain, 2026-10-01): "we are in enemy territory and we have to make sure we are
really careful with our research." Addendum 453's hunter lost on a market I modelled;
this one is scored on sealed planted truth, with the per-shape screens of 464/469/475
as the look, and every look a counted trial.

THE RESEARCH, GRADED (A = peer-reviewed/primary; B = practitioner/working paper/book)
=====================================================================================
WHERE EDGE COMES FROM. Cochrane 2011 (A): expected returns are discount-rate variation —
  premia, not forecastable cash flows; Ilmanen 2011 (B, the practitioner taxonomy): asset
  premia, style premia (value, momentum, carry, defensive), and the behavioural and
  structural reasons each exists; Grossman-Stiglitz 1980 (A): an edge is the return to
  costly information, so it must be paid for by someone — Harris 2003 (B): the utilitarian
  traders who pay it; Shleifer-Vishny 1997, Pontiff 2006 (A): edges persist where
  arbitrage is costly — idiosyncratic risk, illiquidity, short constraints; Nagel 2012 (A):
  reversal is paid liquidity provision; Lo 2004 (A): edges are ecological — they appear,
  are harvested and vanish, so a hunter is a standing process, not a one-off search.
HOW EDGE DECAYS ONCE FOUND. McLean-Pontiff 2016 (A): 26% lower out of sample, 58% lower
  post-publication; Falck-Rej-Thesmar 2022 (A): the year of publication alone explains
  30% of Sharpe decay; Hanson-Sunderam 2014 (A): crowding measured by short interest
  lowers returns; Lou-Polk 2022 (A): comomentum forecasts momentum's crash; Chen-Velikov
  2023 (A): net of costs and decay the strongest anomalies keep ~10 bps. For the hunter:
  a found edge is a shrinking edge, and re-looking at it is the costliest look of all.
HOW EDGE IS HUNTED, AND HOW EACH METHOD FAILS.
  Hypothesis-first (Cochrane; Harvey 2017 presidential address, A): a mechanism stated
  before the look — the estate's known-knowns tier. Fails on anything outside its list.
  Data mining with controls (White 2000, Hansen 2005, Romano-Wolf 2005, STW 1999, A;
  Harvey-Liu-Zhu 2016 t ≥ 3; Chordia-Goyal-Saretto 2020: 2 million strategies, 45% false
  without control; Yan-Zheng 2017: 18,000 signals, real ones survive a bootstrap;
  Novy-Marx 2014: sunspots predict anomalies under OLS): search is legitimate ONLY with
  the universe's own null. Bailey-Borwein-LdP-Zhu 2014 (A): overfitting probability
  rises with the number of configurations tried and is never reported.
  Machine learning (Gu-Kelly-Xiu 2020, Kelly-Malamud-Zhou 2024, A): finds nonlinear
  structure; Avramov-Cheng-Metzker 2023 (A): the gain lives in microcaps, distress and
  high-volatility states and dies under costs; Allen-Karjalainen 1999 (A): evolved rules
  predict but do not profit net of costs; Neely-Weller-Dittmar 1997 (A): the FX
  exception. López de Prado (B): feature importance with clustering against substitution.
  Adaptive allocation (bandits; Badanidiyuru et al. knapsacks — the estate's P-R prior
  for its hunt): sound ONLY when the reward is informative; fed a coin it learns noise.
  Online error control (Foster-Stine 2008 alpha-investing, Wang-Ramdas 2022 e-values, A):
  a standing hunt spends an alpha budget per look and earns some back per discovery —
  the formal version of "every screen is a counted trial".
  Protocol (Arnott-Harvey-Markowitz 2019, B): hypothesis before data; count every trial;
  one holdout, read once; costs; no narrative after the fact.
WHAT THIS MEANS FOR THE ESTATE'S UNIVERSE. Liu-Tsyvinski-Wu 2022 (A): crypto's priced
  factors are market, size, momentum; Menkhoff et al. 2012 (A): currency momentum up to
  10% a year, partly costs; Lustig-Roussanov-Verdelhan 2011 (A): carry and dollar — the
  known-knowns the hypothesis-first hunter should carry per asset class.

THE WORLD (a priori, stated)
============================
A universe of 80 planted instruments, 3,300 dev bars each, on block-bootstrapped real
returns. Class mix: NULL 60%; PREMIUM (drift Sharpe 0.7) 10%; TREND-120 10%; REVERT-OU
7.5%; TOM seasonal 5%; EVENT (40 dated events, +2% CAR) 5%; UNKNOWN 2.5% — a day-of-week
seasonal no stated calendar covers, the unknown-unknown. DECAY: every edge instrument
has a decay bar drawn uniformly over the dev window with probability 0.3; after it the
edge is gone (McLean-Pontiff). CROWDING: once an instrument's edge has been FOUND (a
screen pass), every later look at it sees the edge HALVED (Hanson-Sunderam) — a hunter
that re-looks pays twice.

A LOOK = one shape screen on one (instrument, shape) at the stated candidate: PT direction
for trend/ma/breakout shapes, VR-bootstrap AND PT for stretch, PT on the rule for
oscillator, PT on the TOM calendar for calendar, Corrado rank for events (only where an
event list exists), the hold screen for premium. Each look is ONE counted trial. A pass
= a send to the judge (cost 10 trials — the sweep's grid, not spent here, reported).
The estate's screen (the mean comparison) is the look for the ESTATE arm.

HUNTERS
=======
  estate          the fixed sweep, every shape on every instrument in catalogue order,
                  the estate's mean-comparison screen — what runs today
  estate_screens  the same sweep with the measured per-shape screens — isolates the screen
  hypothesis      hypothesis-first: the hold screen on every instrument FIRST (premium is
                  the largest planted class and the cheapest look), then the known-knowns'
                  shapes in inventory order; never the unknown calendar
  bandit          Thompson sampling over (shape) arms with the measured screens; reward =
                  pass; never re-looks at a found (instrument, shape)
  bandit_relook   the same bandit allowed to re-look — the crowding stress
  datamine_naive  per instrument, the best of 24 rule variants by on-off mean, no control
                  (24 trials per instrument-shape, honestly counted)
  datamine_rc     the same search under White's reality check over the 24
  prioritised     a cheap unsupervised score per instrument (|drift t|, |lag-1 autocorr|,
                  |TOM effect|, variance ratio) orders the sweep — the L1 idea, done honestly
  oracle          knows the truth; the ceiling

SCORE at a fixed budget of looks: EDGES FOUND (distinct live-edge instruments with at least
one pass on a shape the edge is FOR — the honest count; a trend instrument passed by three
trend-shaped screens is ONE edge found), recall of live edges, false INSTRUMENTS (distinct
instruments with a false pass), true finds (the per-(instrument, shape) count), false sends (passes on NULL, on a decayed edge, or on the
wrong shape), looks per true find, judge calls per true find at 10 per send, finds of
the UNKNOWN class (only a universe search can), stale finds (looks spent after decay),
and the crowding tax (re-looks at found instruments).

PLANTS (must go RED)
====================
  --plant coin-bandit    the bandit is fed the estate's coin screen: its true finds must
                         not exceed the uniform sweep's by more than 3 SE
  --plant shuffle-truth  the truth labels are shuffled at scoring: every hunter's true
                         finds must collapse to its false-pass rate

DETERMINISM: one seed per (rep); nothing reads the clock.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
from scipy.signal import lfilter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import scripts.plant_strategies as ps  # noqa: E402
from scripts.mc_edge_screen_shapes3 import (  # noqa: E402
    ma_cross_pos, rsi_pos, pt_p, psr, block_idx, frame, on_off, nw_t, WARM)
from scripts.mc_edge_screen_shapes import RULES as CAL_RULES, YEARS, ranksum_p  # noqa: E402

ANN = 252.0
N = 3300
SHAPES = ("premium", "trend", "breakout", "ma_cross", "stretch", "oscillator", "calendar", "event")
CLASS_MIX = [("NULL", 0.60), ("PREMIUM", 0.10), ("TREND", 0.10), ("REVERT-OU", 0.075),
             ("TOM", 0.05), ("EVENT", 0.05), ("UNKNOWN", 0.025)]
#: which shapes' screens are FOR which planted class (a pass elsewhere is a false send)
FOR = {"PREMIUM": {"premium"}, "TREND": {"trend", "breakout", "ma_cross"}, "REVERT-OU": {"stretch", "oscillator"},
       "TOM": {"calendar"}, "EVENT": {"event"}, "UNKNOWN": set(), "NULL": set()}
JUDGE_COST = 10
P_DECAY = 0.3


# ---------------------------------------------------------------- world
def make_universe(rng, bases, n_inst=80):
    classes = []
    for cls, w in CLASS_MIX:
        classes += [cls] * int(round(w * n_inst))
    classes = (classes + ["NULL"] * n_inst)[:n_inst]
    rng.shuffle(classes)
    inst = []
    tom = CAL_RULES["tom"][:N]; dow = CAL_RULES["dow2"][:N]
    for i, cls in enumerate(classes):
        base = bases[rng.integers(0, len(bases))]; sigma = float(base.std())
        r0 = ps._boot(rng, base, N); r = r0.copy(); events = None
        decay_bar = int(rng.integers(WARM + 300, N - 300)) if (cls != "NULL" and rng.random() < P_DECAY) else None
        live = np.ones(N); live[decay_bar:] = 0.0 if decay_bar else 1.0
        if cls == "PREMIUM":
            r = r + 0.7 * sigma / math.sqrt(ANN) * live
        elif cls == "TREND":
            flips = rng.random(N) < 1 / 120; sign = np.where(np.cumsum(flips) % 2 == 0, 1.0, -1.0)
            r = r + 1.0 * sigma / math.sqrt(ANN) * sign * live
        elif cls == "REVERT-OU":
            phi = 0.5 ** (1 / 10); u = lfilter([1.0], [1.0, -phi], rng.standard_normal(N)); u = u / u.std() * 2 * sigma
            r = r + np.diff(u, prepend=u[0]) * live
        elif cls == "TOM":
            f = tom.mean(); r = r + 0.7 * sigma / (math.sqrt(f) * math.sqrt(ANN)) * tom * live
        elif cls == "UNKNOWN":
            f = dow.mean(); r = r + 0.7 * sigma / (math.sqrt(f) * math.sqrt(ANN)) * dow * live
        elif cls == "EVENT":
            events = np.sort(rng.choice(np.arange(300, N - 20), 40, replace=False))
            for d in events:
                if live[d]:
                    r[d:d + 6] += 0.02 / 6
        inst.append({"id": i, "cls": cls, "r": r, "r_edge": r - r0, "r0": r0, "sigma": sigma,
                     "events": events, "decay_bar": decay_bar})
    return inst


def series_for(ins, found_count):
    """Crowding: each prior find halves the edge the next look sees."""
    if found_count == 0:
        return ins["r"]
    return ins["r0"] + ins["r_edge"] * (0.5 ** found_count)


# ---------------------------------------------------------------- the looks
def _trend_pos(px, n):
    pos = np.zeros(len(px)); pos[n:] = (px[n:] > px[:-n]).astype(float); return pos


def _breakout_pos(px, n, m):
    L = len(px); pos = np.zeros(L); p = 0
    hi = np.full(L, np.nan); lo = np.full(L, np.nan)
    for i in range(max(n, m), L):
        hi[i] = px[i - n:i].max(); lo[i] = px[i - m:i].min()
    for i in range(max(n, m), L):
        if not p and px[i] >= hi[i]:
            p = 1
        elif p and px[i] <= lo[i]:
            p = 0
        pos[i] = p
    return pos


def _stretch_pos(px, n, k):
    L = len(px); c = np.concatenate([[0.0], np.cumsum(px)]); c2 = np.concatenate([[0.0], np.cumsum(px ** 2)])
    pos = np.zeros(L); p = 0
    for i in range(n, L):
        ma = (c[i] - c[i - n]) / n; var = ((c2[i] - c2[i - n]) - n * ma * ma) / (n - 1); sd = math.sqrt(max(var, 0))
        if not p and sd > 0 and px[i] < ma - k * sd:
            p = 1
        elif p and px[i] >= ma:
            p = 0
        pos[i] = p
    return pos


def _vr5(x):
    s5 = np.convolve(x, np.ones(5), "valid"); return float(s5.var(ddof=1) / (5 * x.var(ddof=1))) if x.var() > 0 else 1.0


def look(ins, shape, screen, rng, variant=None):
    """One look: True = pass. `screen` is 'measured' or 'estate' (the mean comparison)."""
    r = ins["_r"]; px = 100.0 * np.exp(np.cumsum(r))
    if shape == "premium":
        return psr(r[WARM:]) >= 0.95 if screen == "measured" else r[WARM:].mean() > 0
    if shape == "event":
        if ins["events"] is None:
            return False
        dates = ins["events"]
        if screen == "estate":
            pos = np.zeros(N)
            for d in dates:
                pos[max(0, d - 5):d + 5] = 1
            return r[pos > 0].mean() > r[pos <= 0].mean()
        ranks = []
        for d in dates:
            w = np.concatenate([r[max(0, d - 120):d], r[d:d + 6]])
            ranks.append(((w.argsort().argsort() + 1)[-6:]).mean() - (len(w) + 1) / 2)
        ranks = np.array(ranks); t = ranks.mean() / (ranks.std(ddof=1) / math.sqrt(len(ranks)))
        return t >= 1.645
    if shape == "calendar":
        tom = CAL_RULES["tom"][:N]; rr, pp = r[WARM:], tom[WARM:]
        return (pt_p(rr, pp) < 0.05) if screen == "measured" else (rr[pp > 0].mean() > rr[pp <= 0].mean())
    if shape == "trend":
        pos = _trend_pos(px, variant or 252)
    elif shape == "breakout":
        pos = _breakout_pos(px, *(variant or (20, 10)))
    elif shape == "ma_cross":
        pos = ma_cross_pos(px, variant or 200)
    elif shape == "stretch":
        pos = _stretch_pos(px, *(variant or (20, 2.0)))
    elif shape == "oscillator":
        pos = rsi_pos(px, *(variant or (14, 30, 70)))
    else:
        raise ValueError(shape)
    rr, pp = frame(r, pos); d, ok = on_off(rr, pp)
    if screen == "estate":
        return ok and d > 0
    if not ok:
        return False
    if shape == "stretch":
        obs = _vr5(r[WARM:]); k = 0
        for _ in range(49):
            k += _vr5(rng.choice(r[WARM:], N - WARM, replace=True)) <= obs
        return (k + 1) / 50 < 0.05 and pt_p(rr, pp) < 0.05
    return pt_p(rr, pp) < 0.05


VARIANTS = {"trend": [(n,) for n in (63, 126, 189, 252)], "ma_cross": [(n,) for n in (50, 100, 150, 200, 250)],
            "breakout": [(n, m) for n in (20, 40, 55) for m in (10, 20)], "stretch": [(n, k) for n in (20, 50, 100) for k in (1.5, 2.0, 2.5)]}


def datamine_look(ins, rng, controlled):
    """Search 24 rule variants across four shapes on one instrument; 24 trials. Returns (pass, shape)."""
    r = ins["_r"]; px = 100.0 * np.exp(np.cumsum(r))
    def best(rr, pxx):
        b, bs = -1e9, None
        for shape, vs in VARIANTS.items():
            for v in vs:
                v1 = v[0] if len(v) == 1 else v
                pos = {"trend": lambda: _trend_pos(pxx, v1), "ma_cross": lambda: ma_cross_pos(pxx, v1),
                       "breakout": lambda: _breakout_pos(pxx, *v), "stretch": lambda: _stretch_pos(pxx, *v)}[shape]()
                a, p = frame(rr, pos); d, ok = on_off(a, p)
                if ok and d > b:
                    b, bs = d, shape
        return b, bs
    obs, shape = best(r, px)
    if not controlled:
        rr, pp = frame(r, {"trend": lambda: _trend_pos(px, 252)}.get(shape, lambda: _trend_pos(px, 252))())
        return (obs > 0 and shape is not None), shape
    k = 0
    for _ in range(29):
        rb = r[block_idx(rng, N)] - r.mean(); k += best(rb, 100.0 * np.exp(np.cumsum(rb)))[0] >= obs
    return (k + 1) / 30 < 0.05, shape


def cheap_score(ins):
    r = ins["_r"][WARM:]; tom = CAL_RULES["tom"][:N][WARM:]
    t_drift = abs(r.mean() / (r.std() / math.sqrt(len(r))))
    ac1 = abs(np.corrcoef(r[:-1], r[1:])[0, 1])
    t_tom = abs(r[tom > 0].mean() - r[tom <= 0].mean()) / (r.std() * math.sqrt(1 / max((tom > 0).sum(), 1) + 1 / max((tom <= 0).sum(), 1)))
    return t_drift + 30 * ac1 + t_tom + 3 * abs(1 - _vr5(r))


# ---------------------------------------------------------------- hunters
def run_hunter(name, inst, budget, rng, screen="measured", plant=None):
    found = {i["id"]: 0 for i in inst}; looked = set(); spent = 0; log = []
    def do_look(i, shape, trials=1, variant=None, dm=None):
        nonlocal spent
        ins = inst[i]; ins["_r"] = series_for(ins, found[i])
        if dm is not None:
            passed, shp = datamine_look(ins, rng, dm); shape = shp or "trend"
        else:
            passed = look(ins, shape, screen, rng, variant)
        spent += trials; looked.add((i, shape))
        if passed:
            found[i] += 1
        log.append((i, shape, bool(passed), spent))
        return passed
    order_shapes = [s for s in SHAPES if s != "event"] + ["event"]
    if name in ("estate", "estate_screens"):
        for shape in order_shapes:
            for i in range(len(inst)):
                if spent >= budget:
                    break
                do_look(i, shape)
    elif name == "hypothesis":
        for i in range(len(inst)):
            if spent >= budget:
                break
            do_look(i, "premium")
        for shape in ("trend", "breakout", "oscillator", "stretch", "calendar", "ma_cross", "event"):
            for i in range(len(inst)):
                if spent >= budget:
                    break
                if found[i]:
                    continue
                do_look(i, shape)
    elif name in ("bandit", "bandit_relook"):
        a = {s: 1.0 for s in SHAPES}; b = {s: 1.0 for s in SHAPES}
        pending = {s: [i for i in range(len(inst))] for s in SHAPES}
        for s in SHAPES:
            rng.shuffle(pending[s])
        while spent < budget:
            avail = [s for s in SHAPES if pending[s]]
            if not avail:
                break
            s = max(avail, key=lambda x: rng.beta(a[x], b[x]))
            i = pending[s].pop()
            if name == "bandit" and found[i]:
                continue
            passed = do_look(i, s)
            a[s] += passed; b[s] += (not passed)
            if name == "bandit_relook" and passed:
                pending[s].append(i); rng.shuffle(pending[s])
    elif name.startswith("datamine"):
        for i in range(len(inst)):
            if spent + 24 > budget:
                break
            do_look(i, None, trials=24, dm=(name == "datamine_rc"))
    elif name == "prioritised":
        for ins in inst:
            ins["_r"] = series_for(ins, 0)
        order = sorted(range(len(inst)), key=lambda i: -cheap_score(inst[i]))
        for i in order:
            for shape in order_shapes:
                if spent >= budget:
                    break
                do_look(i, shape)
    elif name == "oracle":
        for i in range(len(inst)):
            for shape in FOR[inst[i]["cls"]]:
                if spent >= budget:
                    break
                do_look(i, shape)
    return log, found


def score_log(log, inst, truth_perm=None):
    tf = fs = stale = relook = unknown = 0; seen = set(); true_inst = set(); false_inst = set()
    cls_of = {i["id"]: i["cls"] for i in inst}
    if truth_perm is not None:
        ids = [i["id"] for i in inst]; cls_of = {ids[k]: cls_of[ids[truth_perm[k]]] for k in range(len(ids))}
    for i, shape, passed, _ in log:
        if (i, shape) in seen:
            relook += 1
        seen.add((i, shape))
        cls = cls_of[i]
        if passed:
            if shape in FOR[cls] and inst[i]["decay_bar"] is None:
                tf += 1; true_inst.add(i)
            elif shape in FOR[cls] and inst[i]["decay_bar"] is not None:
                stale += 1
            else:
                fs += 1; false_inst.add(i)
            if cls == "UNKNOWN":
                unknown += 1
    looks = len(log)
    live = sum(1 for x in inst if x["cls"] != "NULL" and x["decay_bar"] is None)
    return {"true_finds": tf, "false_sends": fs, "stale_finds": stale, "relooks": relook, "unknown_passes": unknown,
            "edges_found": len(true_inst), "edges_live": live, "recall": len(true_inst) / live if live else None,
            "false_instruments": len(false_inst),
            "looks": looks, "looks_per_true_find": (looks / tf) if tf else None,
            "judge_calls_per_true_find": (JUDGE_COST * (tf + fs + stale) / tf) if tf else None}


HUNTERS = ["estate", "estate_screens", "hypothesis", "bandit", "bandit_relook", "datamine_naive", "datamine_rc", "prioritised", "oracle"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=40)
    ap.add_argument("--budget", type=int, default=240)
    ap.add_argument("--seed", type=int, default=20261001)
    ap.add_argument("--plant", choices=["coin-bandit", "shuffle-truth"], default=None)
    ap.add_argument("--artifact", default=None)
    ap.add_argument("--store", default=None, help="resumable per-rep store (jsonl)")
    ap.add_argument("--reps-from", type=int, default=0, help="first rep index this process computes (others are read from the store)")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    bases = ps._bases()
    hunters = HUNTERS if a.plant is None else (["estate", "bandit"] if a.plant == "coin-bandit" else HUNTERS)
    acc = {h: [] for h in hunters}
    n_edge = {}
    store = Path(a.store) if a.store else None
    done = {}
    if store and store.exists():
        for l in store.read_text(encoding="utf-8").splitlines():
            if l.strip():
                row = json.loads(l); done[(row["rep"], row["hunter"])] = row["score"]; n_edge[row["rep"]] = row["live_edges"]
    for k in range(a.reps_from, a.reps):
        if all((k, h) in done for h in hunters):
            continue
        wrng = np.random.default_rng([a.seed, k])
        inst = make_universe(wrng, bases)
        n_edge[k] = sum(1 for i in inst if i["cls"] != "NULL" and i["decay_bar"] is None)
        for h in hunters:
            if (k, h) in done:
                continue
            hrng = np.random.default_rng([a.seed, k, HUNTERS.index(h)])
            for i in inst:
                i["_r"] = None
            screen = "estate" if h == "estate" or (a.plant == "coin-bandit" and h == "bandit") else "measured"
            log, _ = run_hunter(h, inst, a.budget, hrng, screen=screen)
            perm = hrng.permutation(len(inst)) if a.plant == "shuffle-truth" else None
            sc_ = score_log(log, inst, perm); done[(k, h)] = sc_
            if store:
                with store.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps({"rep": k, "hunter": h, "live_edges": n_edge[k], "score": sc_}) + chr(10))
            print(f"rep {k + 1}/{a.reps} {h} done", flush=True)
    complete = [k for k in range(a.reps) if all((k, h) in done for h in hunters)]
    for h in hunters:
        acc[h] = [done[(k, h)] for k in complete]
    n_edge = [n_edge[k] for k in complete]
    if not complete:
        print("no complete rep yet"); return 0
    res = {}
    a.reps = len(acc[hunters[0]])
    for h in hunters:
        keys = acc[h][0].keys()
        res[h] = {kk: float(np.mean([x[kk] for x in acc[h] if x[kk] is not None])) if any(x[kk] is not None for x in acc[h]) else None for kk in keys}
        res[h]["true_find_se"] = float(np.std([x["true_finds"] for x in acc[h]], ddof=1) / math.sqrt(a.reps))
    print(f"\nEDGE HUNT at a budget of {a.budget} looks, universe 80 ({np.mean(n_edge):.1f} live edges on average), {a.reps} reps" + (f"  [PLANT {a.plant}]" if a.plant else ""))
    print(f"{'hunter':16s}{'edges found':>12s}{'recall':>8s}{'false inst':>11s}{'true finds':>11s}{'false sends':>12s}{'stale':>7s}{'relooks':>9s}{'unknown':>9s}{'looks/find':>11s}{'judge/find':>11s}")
    for h in hunters:
        v = res[h]
        print(f"{h:16s}{v['edges_found']:12.1f}{(v['recall'] or 0)*100:7.0f}%{v['false_instruments']:11.1f}{v['true_finds']:11.1f}{v['false_sends']:12.1f}{v['stale_finds']:7.1f}{v['relooks']:9.1f}{v['unknown_passes']:9.2f}"
              f"{(v['looks_per_true_find'] if v['looks_per_true_find'] is not None else float('nan')):11.1f}"
              f"{(v['judge_calls_per_true_find'] if v['judge_calls_per_true_find'] is not None else float('nan')):11.1f}")
    payload = {"seed": a.seed, "reps": a.reps, "budget": a.budget, "plant": a.plant, "results": res, "live_edges_mean": float(np.mean(n_edge))}
    if a.plant == "coin-bandit":
        d = res["bandit"]["true_finds"] - res["estate"]["true_finds"]; se = math.sqrt(res["bandit"]["true_find_se"] ** 2 + res["estate"]["true_find_se"] ** 2)
        red = d < 3 * se
        print(f"\nPLANT coin-bandit: bandit minus uniform sweep {d:+.2f} true finds vs 3 SE {3 * se:.2f} -> " + ("RED (a bandit fed a coin learns nothing)" if red else "GREEN: FIX THE HARNESS"))
        payload["plant_result"] = "RED" if red else "GREEN"
    elif a.plant == "shuffle-truth":
        worst = max(res[h]["true_finds"] / max(res[h]["true_finds"] + res[h]["false_sends"] + res[h]["stale_finds"], 1) for h in hunters)
        red = worst < 0.25
        print(f"\nPLANT shuffle-truth: largest share of passes that score as true finds under shuffled truth {worst*100:.0f}% -> " + ("RED (finds collapse to the pass rate)" if red else "GREEN: FIX THE HARNESS"))
        payload["plant_result"] = "RED" if red else "GREEN"
    if a.artifact:
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(a.artifact).write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        print(f"\nartifact: {a.artifact}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
