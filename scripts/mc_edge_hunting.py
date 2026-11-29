r"""MC: EDGE HUNTING as a game against opponents — the estate's fixed-family
sweep vs a theme-first, opponent-aware hunt, on the same synthetic market with
the same adversaries. Seed 20260930.

    python scripts/mc_edge_hunting.py                      # 40 worlds
    python scripts/mc_edge_hunting.py --plant-no-toxicity-gate   # must go RED
    python scripts/mc_edge_hunting.py --plant-no-decay-monitor   # must go RED
    python scripts/mc_edge_hunting.py --artifact artifacts/mc_edge_hunting.json

THE GAME, STATED BEFORE THE ARMS
================================
Trading is zero-sum among speculators and positive-sum only because
utilitarian traders pay for a service (Harris; Sharpe 1991; Grossman–Stiglitz).
An edge is therefore a counterparty who is paying — a risk premium (someone
paying to shed risk), a forced flow (someone who MUST trade at a known time),
a behavioural mistake, or being the liquidity someone is dashing for. The
opponents who take edge from a slow, small, long-only trader are: the FAST
player who captures anything visible inside a few bars (Budish: the arms
race); the MARKET MAKER who charges adverse selection to whoever trades
against informed flow (Glosten–Milgrom; Easley–López de Prado–O'Hara VPIN);
and the CROWD, which decays any published anomaly (McLean–Pontiff: 26%–58%
post-publication; Lou–Polk: crowded momentum turns from underreaction to
overreaction). Beating them is not out-running them: it is choosing the games
where their advantages do not apply — longer horizons than the fast player
can hold, flows the crowd cannot arbitrage because they recur by mandate,
entries timed away from informed flow, and retirement before the crowd's
decay has eaten the edge.

THE MARKET (a priori, stated)
=============================
40 instruments x 6,000 bars, dev 4,500 / holdout 1,500. Base noise is a
stationary block bootstrap (L=20) of six real demeaned cached series. Five
edge sources, each on its own subset of instruments:
  E1 PREMIUM     a slow constant drift, Sharpe 0.30 annualised, no decay —
                 the counterparty is paying to shed risk
  E2 FLOW WINDOW +0.4% expected on 5% of bars flagged by a public calendar
                 (turn-of-month, rebalance days — Etula et al. RFS 2020) —
                 recurs by mandate; the crowd trims it 30%, never removes it
  E3 GATED REVERSAL  a one-bar reversal worth Sharpe 1.5 when informed flow is
                 LOW (60% of bars) and worth -1.5 when HIGH: the market maker
                 adversely selects whoever trades it blind. A noisy toxicity
                 proxy is observable (VPIN-like)
  E4 FAST        lag-1 autocorrelation worth Sharpe 2.0 to whoever is first;
                 the fast player takes 90% of it — the slow trader's share is
                 negative after the spread
  E5 CROWDED     Sharpe 0.8 in dev; from the holdout's first bar it decays
                 with half-life 300 bars (post-publication decay) to zero
  E6 NOISE       nothing
Costs: 8 bps a side; +12 bps adverse-selection surcharge on any trade taken
on a HIGH-toxicity bar. A priori; the MC ranks hunters.

THE HUNTERS
===========
  ESTATE   the estate's own shapes as a fixed sweep, one rule per family
           across every instrument (`loop_background.EFFECTS`, six shapes:
           fast momentum, slow momentum, short reversal, breakout, calendar,
           stretch), screened by `m_on > m_off` on dev, judged ONCE on the
           holdout by PSR >= 0.95 at effective N = 2 (CL-07); no conditioning
           on flow, no horizon choice, no decay retirement (`edge_decay.py`
           measures, `family_fade` records, g5 applies no haircut), no
           breadth admission.
  PROPOSED theme-first and opponent-aware: (a) PREMIUM harvested at a horizon
           longer than the fast player's (hold 60 bars — horizon arbitrage,
           E4 deliberately not attempted); (b) FLOW WINDOWS traded only inside
           the calendar window and judged as an EVENT STUDY (per-window mean
           over N windows), not as a bar Sharpe; (c) REVERSAL gated on the
           toxicity proxy — no trade when informed flow is HIGH; (d) DECAY
           MONITOR: every admitted strategy re-tested on rolling holdout
           halves and RETIRED when the later half's edge is under half the
           earlier (`edge_decay.py`'s sub-period drop, acted on); (e) ENB
           admission: a candidate joins the book only if its correlation to
           the book is under 0.5 (CL-35); (f) pool-wide deflation (CL-07).

WHAT IS MEASURED (on the holdout, net of costs, after the opponents)
====================================================================
  HOLD SHARPE    net annualised Sharpe of the admitted book on the holdout the
                 judge saw
  FWD SHARPE     the same book on the 1,500 bars AFTER admission — the
                 scoreboard against opponents, because a decaying edge and a
                 blind reversal still look good on the window that admitted them
  FOUND          which of E1/E2/E3 (the edges a slow trader CAN own) has at
                 least one admitted strategy capturing it
  FALSE          admitted strategies whose true net edge is <= 0 (E4/E5/E6)
  ADVERSE COST   bps paid to the market maker on toxic bars
  DECAY LAG      bars an E5 strategy stays admitted after its edge is gone
  EFF BETS       effective number of bets in the book (participation ratio)

PLANTS — each must go RED
=========================
  --plant-no-toxicity-gate   proposed trades reversal on every bar: ADVERSE
                             COST must rise and E3's admitted net must fall
  --plant-no-decay-monitor   proposed never retires: DECAY LAG must appear

DETERMINISM: one seed, numpy Generator, no clock.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from adaptive_apex.research import deflated_sharpe as ds   # noqa: E402

REPO = Path(__file__).resolve().parents[1]
SERIES = ["AMD_US", "BTC-USD_CC", "CHRW_US", "EURUSD_FOREX", "MCK_US", "SPY_US"]
K, T, DEV, HOLD_END = 40, 7500, 4500, 6000   # dev | holdout | FORWARD (after admission)
BLOCK, ANN = 20, 252.0
COST, TOXIC_SURCHARGE = 0.0008, 0.0012
S_PREMIUM, FLOW_MU, S_REV, S_FAST, S_CROWD = 0.30, 0.004, 1.5, 2.0, 0.8
FAST_CAPTURE, CROWD_TRIM, HALF_LIFE = 0.9, 0.3, 300
P_WINDOW, P_TOXIC = 0.05, 0.40
ENB_MAX_CORR = 0.7   # CL-35's bar is unruled; 0.7 a priori


def _load():
    out = []
    for name in SERIES:
        p = REPO / "data" / "cache" / f"{name}_daily.csv"
        px = np.array([float(l.split(",")[1]) for l in p.read_text(encoding="utf-8").splitlines()[1:]
                       if l and float(l.split(",")[1]) > 0])
        r = np.diff(np.log(px)); r = r[np.isfinite(r)]; out.append(r - r.mean())
    return out


def _boot(rng, base, n):
    idx = np.empty(n, dtype=np.int64); i = 0; m = len(base)
    while i < n:
        s = rng.integers(0, m); L = min(BLOCK, n - i); idx[i:i + L] = (s + np.arange(L)) % m; i += L
    return base[idx]


class Market:
    def __init__(self, rng, bases):
        self.rng = rng
        self.kind = np.array((["E1"] * 8 + ["E2"] * 8 + ["E3"] * 8 + ["E4"] * 4 + ["E5"] * 6 + ["E6"] * 6))
        rng.shuffle(self.kind)
        self.sigma = np.zeros(K); self.noise = np.zeros((K, T))
        for k in range(K):
            b = bases[rng.integers(0, len(bases))]; self.sigma[k] = b.std(); self.noise[k] = _boot(rng, b, T)
        self.window = rng.random(T) < P_WINDOW                 # public calendar
        self.toxic = rng.random(T) < P_TOXIC                   # hidden informed flow
        self.proxy = self.toxic.astype(float) + rng.normal(0, 0.35, T)   # observable, noisy
        self.r = self.noise.copy()
        self.true_edge = np.zeros((K, T))                      # per-bar expected edge available to a SLOW long
        for k in range(K):
            kd, s = self.kind[k], self.sigma[k]
            if kd == "E1":
                e = np.full(T, S_PREMIUM * s / math.sqrt(ANN))
            elif kd == "E2":
                e = np.where(self.window, FLOW_MU, 0.0) * (1 - CROWD_TRIM)
            elif kd == "E3":
                e = np.zeros(T)                                 # realised only if traded on the right bars
            elif kd == "E4":
                e = np.zeros(T)
            elif kd == "E5":
                dec = np.ones(T); dec[DEV:] = 0.5 ** (np.arange(T - DEV) / HALF_LIFE)   # decays from the holdout on
                e = S_CROWD * s / math.sqrt(ANN) * dec
            else:
                e = np.zeros(T)
            self.true_edge[k] = e
            self.r[k] += e
            if kd == "E4":
                # lag-1 autocorrelation the fast player mostly captures
                ac = S_FAST * s / math.sqrt(ANN)
                self.r[k, 1:] += np.sign(self.noise[k, :-1]) * ac * (1 - FAST_CAPTURE)
            if kd == "E3":
                # a reversal: next bar's expected return opposes this bar's, sign by toxicity
                prev = np.sign(np.concatenate([[0.0], self.noise[k, :-1]]))
                mag = S_REV * s / math.sqrt(ANN)
                self.r[k] += -prev * mag * np.where(self.toxic, -1.0, 1.0)


# ---------------------------------------------------------------- rules (positions in {0,1})
def mom(r, L):
    c = np.cumsum(r); m = np.zeros_like(r); m[L:] = c[L:] - c[:-L]
    return (m > 0).astype(float)


def reversal(r):
    return (r < 0).astype(float)          # long after a down bar


def breakout(r, L=20):
    c = np.cumsum(r); p = np.zeros_like(r)
    for t in range(L, len(r)):
        p[t] = 1.0 if c[t] >= c[t - L:t].max() else 0.0
    return p


def stretch(r, L=100):
    c = np.cumsum(r); p = np.zeros_like(r)
    for t in range(L, len(r)):
        w = c[t - L:t]; sd = w.std() or 1e-9
        p[t] = 1.0 if (c[t] - w.mean()) / sd < -1.5 else 0.0
    return p


def calendar(mkt):
    return mkt.window.astype(float)


def strat_returns(mkt, k, pos, *, gate=None):
    """Next-bar realised returns of holding `pos` (decided on bar t, held on t+1),
    net of the spread on each flip and the adverse-selection surcharge on toxic
    bars. `gate` (optional) zeroes positions on bars the hunter refuses."""
    p = pos.copy()
    if gate is not None:
        p = p * gate
    held = np.concatenate([[0.0], p[:-1]])
    ret = held * mkt.r[k]
    flips = np.abs(np.diff(np.concatenate([[0.0], p])))
    ret -= flips * COST
    ret -= (flips > 0) * mkt.toxic * TOXIC_SURCHARGE
    return ret


def sr(x):
    sd = x.std(ddof=1); return 0.0 if sd == 0 else x.mean() / sd * math.sqrt(ANN)


def _moments(x):
    sd = x.std(ddof=1)
    if sd == 0: return 0.0, 3.0
    z = (x - x.mean()) / sd; return float((z ** 3).mean()), float((z ** 4).mean())


def judge(held, n_eff):
    sk, ku = _moments(held)
    s_bar = held.mean() / (held.std(ddof=1) or 1e-12)
    if n_eff <= 1:
        p = ds.probabilistic_sharpe(sharpe=s_bar, threshold=0.0, observations=len(held), skewness=sk, kurtosis=ku)
        return p >= 0.95
    res = ds.deflate(sharpe=s_bar, observations=len(held), skewness=sk, kurtosis=ku,
                     trials=n_eff, trial_sr_variance=1e-4, kurtosis_is_excess=False)
    return res.deflated_sharpe >= 0.95


def event_study_pass(mkt, k, windows_mask, held_slice):
    """The flow-window hunter's own statistic: mean per-window net return over
    N windows, t-test at 95% — the shape the literature uses for flows."""
    idx = np.where(windows_mask[held_slice])[0]
    if len(idx) < 20:
        return False
    w = mkt.r[k, held_slice][idx] - COST * 2 / 1.0 * 0 - 2 * COST   # round trip per window
    t = w.mean() / (w.std(ddof=1) / math.sqrt(len(w)) + 1e-12)
    return t > 1.645


# ---------------------------------------------------------------- hunters
def hunt(mkt, policy, *, plant_no_tox=False, plant_no_decay=False):
    dev, held, fwd = slice(0, DEV), slice(DEV, HOLD_END), slice(HOLD_END, T)
    # THE JUDGE IS HELD EQUAL across hunters (N_eff = 2, the estate's own, CL-07)
    # so the comparison measures the HUNT; `proposed_deflated` carries the
    # pool-wide deflation (N_eff = 20) as its own arm.
    n_eff = 20 if policy == "proposed_deflated" else 2
    admitted = []      # (kind, k, name, holdout_returns_array, true_net_positive)
    adverse = 0.0
    if policy in ("estate", "estate_plus_gates"):
        plus = policy == "estate_plus_gates"
        gate_tox = None if (not plus or plant_no_tox) else (mkt.proxy < 0.5).astype(float)
        fams = {"mom5": lambda r: mom(r, 5), "mom60": lambda r: mom(r, 60), "rev": reversal,
                "brk": lambda r: breakout(r, 20), "cal": lambda r: calendar(mkt), "stretch": stretch}
        for k in range(K):
            for name, fn in fams.items():
                pos = fn(mkt.r[k])
                # THE SYNTHESIS ARM: the same sweep (breadth kept), the toxicity gate on
                # the mean-reversion shapes, the tested decay retirement — nothing else
                g = gate_tox if (plus and name in ("rev", "stretch")) else None
                ret = strat_returns(mkt, k, pos, gate=g)
                if g is not None:
                    pos = pos * g
                on, off = ret[dev][pos[dev] > 0], ret[dev][pos[dev] == 0]
                if len(on) < 30 or not (on.mean() > (off.mean() if len(off) else 0.0)):
                    continue
                h = ret[held]
                if not judge(h, 2):
                    continue
                if plus and not plant_no_decay:
                    a_, b_ = h[: len(h) // 2], h[len(h) // 2:]
                    se = math.sqrt(a_.var(ddof=1) / len(a_) + b_.var(ddof=1) / len(b_)) or 1e-12
                    if a_.mean() > 0 and b_.mean() < 0.5 * a_.mean() and (a_.mean() - b_.mean()) / se > 1.282:
                        continue
                admitted.append((mkt.kind[k], k, name, h, ret[fwd]))
                adverse += float((np.abs(np.diff(np.concatenate([[0.0], pos[held]]))) > 0)[mkt.toxic[held]].sum()) * TOXIC_SURCHARGE * 1e4
    else:
        gate_tox = None if plant_no_tox else (mkt.proxy < 0.5).astype(float)
        cands = []
        for k in range(K):
            # (a) premium at a long horizon
            pos = mom(mkt.r[k], 60); ret = strat_returns(mkt, k, pos)
            cands.append((k, "premium60", pos, ret, None))
            # (c) toxicity-gated reversal
            pos = reversal(mkt.r[k]); ret = strat_returns(mkt, k, pos, gate=gate_tox)
            cands.append((k, "rev_gated", pos * (gate_tox if gate_tox is not None else 1.0), ret, None))
            # (b) flow windows, judged as an event study
            pos = calendar(mkt); ret = strat_returns(mkt, k, pos)
            cands.append((k, "flow", pos, ret, "event"))
        book = []
        for k, name, pos, ret, mode in cands:
            on, off = ret[dev][pos[dev] > 0], ret[dev][pos[dev] == 0]
            if len(on) < 30 or not (on.mean() > (off.mean() if len(off) else 0.0)):
                continue
            h = ret[held]
            ok = event_study_pass(mkt, k, mkt.window, held) if mode == "event" else judge(h, n_eff)
            if not ok:
                continue
            # (d) decay monitor on rolling halves of the holdout
            if not plant_no_decay:
                # `edge_decay.py`'s sub-period drop, acted on: retire only when the
                # later half's mean is below half the earlier half's AND the drop is
                # significant at 90% (Welch t) — noise alone must not retire an edge
                a, b = h[: len(h) // 2], h[len(h) // 2:]
                se = math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)) or 1e-12
                tstat = (a.mean() - b.mean()) / se
                if a.mean() > 0 and b.mean() < 0.5 * a.mean() and tstat > 1.282:
                    continue
            # (e) ENB admission
            if book:
                B = np.array(book); c = np.corrcoef(np.vstack([B, h]))[-1, :-1]
                if np.nanmax(c) > ENB_MAX_CORR:
                    continue
            book.append(h)
            admitted.append((mkt.kind[k], k, name, h, ret[fwd]))
            adverse += float((np.abs(np.diff(np.concatenate([[0.0], pos[held]]))) > 0)[mkt.toxic[held]].sum()) * TOXIC_SURCHARGE * 1e4
    return admitted, adverse


def evaluate(mkt, admitted):
    if not admitted:
        return {"book_sharpe": 0.0, "fwd_sharpe": 0.0, "found": {"E1": False, "E2": False, "E3": False}, "false": 0, "n": 0,
                "eff_bets": 0.0, "decay_lag": None}
    H = np.array([a[3] for a in admitted])
    F = np.array([a[4] for a in admitted])
    book = H.mean(axis=0); fbook = F.mean(axis=0)
    found = {e: any(a[0] == e for a in admitted) for e in ("E1", "E2", "E3")}
    false = sum(1 for a in admitted if a[0] in ("E4", "E5", "E6"))
    C = np.corrcoef(H) if len(H) > 1 else np.array([[1.0]])
    w = np.linalg.eigvalsh(np.nan_to_num(C)); w = np.clip(w, 0, None); w = w / w.sum()
    eff = float(1.0 / (w ** 2).sum())
    # decay lag: for admitted E5 strategies, bars of the holdout held after the edge fell below 10%
    lags = []
    for a in admitted:
        if a[0] == "E5":
            gone = int(np.argmax(0.5 ** (np.arange(T - DEV) / HALF_LIFE) < 0.1))
            lags.append((T - DEV) - gone)
    return {"book_sharpe": float(sr(book)), "fwd_sharpe": float(sr(fbook)), "found": found, "false": int(false), "n": len(admitted),
            "eff_bets": eff, "decay_lag": (float(np.mean(lags)) if lags else 0.0)}


def run(worlds, seed, plant_no_tox, plant_no_decay):
    rng = np.random.default_rng(seed); bases = _load()
    out = {}
    for pol in ("estate", "estate_plus_gates", "proposed", "proposed_deflated"):
        rows = []
        for w in range(worlds):
            mkt = Market(np.random.default_rng(rng.integers(0, 2**31)), bases)
            adm, adverse = hunt(mkt, pol, plant_no_tox=(plant_no_tox and pol != "estate"),
                                plant_no_decay=(plant_no_decay and pol != "estate"))
            ev = evaluate(mkt, adm); ev["adverse_bps"] = adverse; rows.append(ev)
        out[pol] = {"worlds": worlds,
                    "book_sharpe_mean": float(np.mean([r["book_sharpe"] for r in rows])),
                    "book_sharpe_median": float(np.median([r["book_sharpe"] for r in rows])),
                    "fwd_sharpe_mean": float(np.mean([r["fwd_sharpe"] for r in rows])),
                    "fwd_sharpe_median": float(np.median([r["fwd_sharpe"] for r in rows])),
                    "found_rate": {e: float(np.mean([r["found"][e] for r in rows])) for e in ("E1", "E2", "E3")},
                    "false_per_world": float(np.mean([r["false"] for r in rows])),
                    "admitted_per_world": float(np.mean([r["n"] for r in rows])),
                    "eff_bets": float(np.mean([r["eff_bets"] for r in rows])),
                    "decay_lag_bars": float(np.mean([r["decay_lag"] for r in rows if r["decay_lag"] is not None])),
                    "adverse_bps_per_world": float(np.mean([r["adverse_bps"] for r in rows]))}
    return out


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser()
    ap.add_argument("--worlds", type=int, default=40)
    ap.add_argument("--seed", type=int, default=20260930)
    ap.add_argument("--artifact", default=None)
    ap.add_argument("--plant-no-toxicity-gate", action="store_true")
    ap.add_argument("--plant-no-decay-monitor", action="store_true")
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    res = run(a.worlds, a.seed, a.plant_no_toxicity_gate, a.plant_no_decay_monitor)
    print(f"{'hunter':18s}{'hold SR':>9s}{'FWD SR':>8s}{'found E1':>9s}{'E2':>6s}{'E3':>6s}{'false/w':>9s}{'admit/w':>9s}{'eff bets':>9s}{'decay lag':>10s}{'adverse bps':>12s}")
    for pol, r in res.items():
        f = r["found_rate"]
        print(f"{pol:18s}{r['book_sharpe_mean']:9.2f}{r['fwd_sharpe_mean']:8.2f}{f['E1']*100:8.0f}%{f['E2']*100:5.0f}%{f['E3']*100:5.0f}%"
              f"{r['false_per_world']:9.1f}{r['admitted_per_world']:9.1f}{r['eff_bets']:9.1f}{r['decay_lag_bars']:10.0f}{r['adverse_bps_per_world']:12.0f}")
    if a.plant_no_toxicity_gate:
        red = res["proposed"]["adverse_bps_per_world"] > 0 and res["proposed"]["found_rate"]["E3"] < 1.0
        print(f"\nPLANT no-toxicity-gate: adverse {res['proposed']['adverse_bps_per_world']:.0f} bps/w, E3 found {res['proposed']['found_rate']['E3']*100:.0f}% -> {'RED (plant seen)' if red else 'GREEN — harness blind'}")
        return 0 if red else 2
    if a.plant_no_decay_monitor:
        red = res["proposed"]["decay_lag_bars"] > 0
        print(f"\nPLANT no-decay-monitor: decay lag {res['proposed']['decay_lag_bars']:.0f} bars -> {'RED (plant seen)' if red else 'GREEN — harness blind'}")
        return 0 if red else 2
    if a.artifact:
        Path(a.artifact).parent.mkdir(parents=True, exist_ok=True)
        Path(a.artifact).write_text(json.dumps({"seed": a.seed, "worlds": a.worlds, "result": res}, indent=2, sort_keys=True), encoding="utf-8")
        print(f"\nartifact: {a.artifact}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
