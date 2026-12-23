r"""MC gate and PANEL measurement for CL-1565 simulation 7: REINFORCEMENT-LEARNING
agents. Pre-registered in `research/R-CL1565-8-rl-agents-prereg.md` (f9c5d9df7),
committed BEFORE this script.

    py -3.14 scripts/mc_cl1565_rl_agents.py                        # gate: K1, K1b, K2-K5
    py -3.14 scripts/mc_cl1565_rl_agents.py --all-plants           # each plant RED
    py -3.14 scripts/mc_cl1565_rl_agents.py --real --cache-dir <live cache> --run-on <day> \
        --out artifacts/cl1565_sim7/real_<day>.json

RESEARCH ONLY. Nothing in the loops reads this. THE HOLDOUT IS NOT READ (the
panel's `_test_span` truncation, as simulation 6). No reservation is written.

ARMS (prereg §2): QT tabular Q-learning per series (48 states; alpha 0.05, gamma
0.9, epsilon 0.1, 20 passes, 5 seeds, test position = mean of the 5 greedy
policies); PPO (stable_baselines3 defaults, MlpPolicy) pooled across the panel,
one model per test year trained only on fit bars dated in earlier years, 200,000
timesteps, 3 seeds, test position = mean of the 3 greedy policies.

R1 PROVENANCE: QT's constants are Sutton & Barto ch. 6's textbook defaults,
chosen a priori and untuned; PPO's are the library's defaults; 200,000 / 50,000
timesteps, seed counts, world sizes and the planted drift chosen a priori (prereg
§2, §4); 2.94 = Bonferroni two-sided 0.05 over the programme's 15 arms.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from typing import Dict, List, Tuple

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

import scripts.mc_cl1565_panel as pn                      # noqa: E402
import scripts.mc_cl1565_weighted_ensemble as s1          # noqa: E402
import scripts.mc_cl1565_mined_rules as s6                # noqa: E402

R24 = {
    "red": [
        "--plant-lookahead: QT's state reads the sign of r_{t+1}. K3 RED - QT's "
        "positions through t0 move when returns after t0 are replaced.",
        "--plant-calendar-leak: PPO's training-bar selector ignores the cutoff "
        "year. K3 RED - it returns bars dated in or after the cutoff.",
        "--plant-cost-free: no charge. K4 RED - net differs from gross - (c/2)|dp|.",
    ],
    "green": ["the same worlds, the same seed, no flag: K1, K1b, K2-K5 OK, exit 0."],
    "same_path": ("`_qt_sign_view` (what QT's state reads), `_year_ok` (the cutoff), "
                  "`_rl_charge` (the charge): one function each, rebound and restored."),
}

SEED = 20261223
BAR_T = 2.94
EXPLORATORY_T = 1.645
WARMUP = 252
WORLD_BARS = 2000
LOW_COST = 2.5e-4
QT_ALPHA, QT_GAMMA, QT_EPS, QT_PASSES, QT_SEEDS = 0.05, 0.9, 0.1, 20, 5
PPO_STEPS, PPO_SEEDS, PPO_GATE_STEPS = 200_000, 3, 50_000
OBS_LAGS, EPISODE = 20, 252
E_WORLDS, N_WORLDS, PPO_GATE_SERIES = 30, 150, 20
ARMS = ("QT", "PPO")


def _sd20_threshold() -> float:
    rng = np.random.default_rng(1)
    sds = rng.normal(0, 0.01, size=(20_000, 20)).std(axis=1, ddof=1)
    return float(np.quantile(sds, 2 / 3))


SD20_Q = _sd20_threshold()


# ---------------------------------------------------------------------------
# shared arithmetic
# ---------------------------------------------------------------------------
def _rl_charge(pos: np.ndarray, ret: np.ndarray, cost: float) -> np.ndarray:
    return s6._rule_charge(pos, ret, cost)


def _year_ok(years: np.ndarray, cutoff: int) -> np.ndarray:
    return years < cutoff


def sd_prev(lr: np.ndarray, n: int) -> np.ndarray:
    """sd of log returns over [t-n+1, t] (ddof 1); nan before full."""
    return s6._rolling_sd(lr, n)


# ---------------------------------------------------------------------------
# QT
# ---------------------------------------------------------------------------
def _qt_sign_view(lr_full: np.ndarray, close: np.ndarray, t: int) -> Tuple[int, int, int]:
    """Signs QT's state may read at bar t (full-series index): through t only."""
    return (int(lr_full[t] > 0), int(close[t] > close[t - 5]), int(close[t] > close[t - 20]))


def qt_states(close: np.ndarray, warm: int, fit_end: int) -> np.ndarray:
    """(T,) state index without position, for post-warmup bars."""
    lr = np.zeros(len(close))
    lr[1:] = np.diff(np.log(close))
    sd20 = sd_prev(lr, 20)
    post = sd20[warm:]
    q1, q2 = np.nanquantile(post[:fit_end], [1 / 3, 2 / 3])
    T = len(close) - warm
    out = np.empty(T, dtype=np.int64)
    for i in range(T):
        t = warm + i
        a, b, c = _qt_sign_view(lr, close, t)
        v = post[i]
        terc = 0 if v <= q1 else (1 if v <= q2 else 2)
        out[i] = ((a * 2 + b) * 2 + c) * 3 + terc
    return out


def qt_train(states: np.ndarray, ret: np.ndarray, scale: np.ndarray, cost: float,
             fit_end: int, seed: int) -> np.ndarray:
    rng = random.Random(seed)
    Q = np.zeros((24, 2, 2))                         # (state, position, action)
    half = cost / 2.0
    start = 1
    for _ in range(QT_PASSES):
        pos = 0
        for t in range(start, fit_end - 1):
            s = states[t]
            if rng.random() < QT_EPS:
                a = rng.randrange(2)
            else:
                q = Q[s, pos]
                a = 1 if q[1] > q[0] else 0
            sc = scale[t]
            r = (ret[t + 1] * a - half * abs(a - pos)) / sc if sc > 0 else 0.0
            s2 = states[t + 1]
            Q[s, pos, a] += QT_ALPHA * (r + QT_GAMMA * Q[s2, a].max() - Q[s, pos, a])
            pos = a
    return Q


def qt_positions(Q: np.ndarray, states: np.ndarray) -> np.ndarray:
    pos, out = 0, np.empty(len(states))
    for t, s in enumerate(states):
        q = Q[s, pos]
        pos = 1 if q[1] > q[0] else 0               # ties to flat (prereg §5)
        out[t] = pos
    return out


def qt_arm(close, warm, ret, cost, fit_end, seed_base) -> Tuple[np.ndarray, List[np.ndarray]]:
    states = qt_states(close, warm, fit_end)
    lr = np.zeros(len(close))
    lr[1:] = np.diff(np.log(close))
    scale = np.nan_to_num(sd_prev(lr, 60)[warm:], nan=0.0)
    per_seed = []
    for k in range(1, QT_SEEDS + 1):
        Q = qt_train(states, ret, scale, cost, fit_end, seed_base + k)
        per_seed.append(qt_positions(Q, states))
    return np.mean(per_seed, axis=0), per_seed


# ---------------------------------------------------------------------------
# PPO
# ---------------------------------------------------------------------------
def obs_arrays(close: np.ndarray, warm: int) -> Tuple[np.ndarray, np.ndarray]:
    """(z, scale): vol-scaled log returns (clipped +-10) and sd60 through t."""
    lr = np.zeros(len(close))
    lr[1:] = np.diff(np.log(close))
    sd = sd_prev(lr, 60)
    prev = np.concatenate([[np.nan], sd[:-1]])
    with np.errstate(invalid="ignore", divide="ignore"):
        z = np.clip(lr / prev, -10, 10)
    z = np.nan_to_num(z, nan=0.0)
    return z[warm:], np.nan_to_num(sd[warm:], nan=0.0)


def train_ranges(series: List[dict], cutoff: int) -> List[Tuple[int, int, int]]:
    """(series index, first, end) of fit-span bars dated before `cutoff`."""
    out = []
    for k, s in enumerate(series):
        ok = _year_ok(s["years"][:s["a"]], cutoff)
        idx = np.flatnonzero(ok)
        if len(idx) == 0:
            continue
        end = int(idx[-1]) + 1
        first = OBS_LAGS
        if end - first >= EPISODE + 2:
            out.append((k, first, end))
    return out


def _make_env(series: List[dict], ranges, seed: int):
    import gymnasium as gym

    class LaneEnv(gym.Env):
        observation_space = gym.spaces.Box(-10.0, 10.0, shape=(OBS_LAGS + 1,), dtype=np.float32)
        action_space = gym.spaces.Discrete(2)

        def __init__(self):
            super().__init__()
            self._rng = random.Random(seed)

        def _obs(self):
            z = self.s["z"][self.t - OBS_LAGS + 1:self.t + 1]
            return np.concatenate([z, [self.pos]]).astype(np.float32)

        def reset(self, *, seed=None, options=None):
            super().reset(seed=seed)
            k, first, end = ranges[self._rng.randrange(len(ranges))]
            self.s = series[k]
            self.t = self._rng.randrange(first, end - EPISODE - 1)
            self.stop = self.t + EPISODE
            self.pos = 0
            return self._obs(), {}

        def step(self, action):
            a = int(action)
            s, t = self.s, self.t
            sc = s["scale"][t]
            net = s["ret"][t + 1] * a - (s["cost"] / 2.0) * abs(a - self.pos)
            r = net / sc if sc > 0 else 0.0
            self.pos = a
            self.t += 1
            done = self.t >= self.stop
            return self._obs(), float(r), done, False, {}

    return LaneEnv()


def ppo_train(series, cutoff: int, seed: int, steps: int, path: str) -> dict:
    import torch
    from stable_baselines3 import PPO
    torch.set_num_threads(1)
    ranges = train_ranges(series, cutoff)
    if not ranges:
        return {"cutoff": cutoff, "seed": seed, "trained": False, "bars": 0}
    env = _make_env(series, ranges, seed)
    model = PPO("MlpPolicy", env, seed=seed, verbose=0, device="cpu")
    model.learn(total_timesteps=steps)
    model.save(path)
    return {"cutoff": cutoff, "seed": seed, "trained": True, "path": path,
            "bars": int(sum(e - f for _k, f, e in ranges)), "steps": steps}


def ppo_positions(model, s: dict) -> np.ndarray:
    T = len(s["ret"])
    out = np.zeros(T)
    pos = 0
    for t in range(OBS_LAGS, T):
        o = np.concatenate([s["z"][t - OBS_LAGS + 1:t + 1], [pos]]).astype(np.float32)
        a, _ = model.predict(o, deterministic=True)
        pos = int(a)
        out[t] = pos
    return out


# ---------------------------------------------------------------------------
# the real panel
# ---------------------------------------------------------------------------
def load_one(args) -> dict:
    stem, cache_dir, cost = args
    series, a, b, warm = s6._series(stem, cache_dir)
    close = np.array([v for _d, v in series], dtype=float)
    dates = [d for d, _v in series][warm:]
    lr = np.zeros(len(close))
    lr[1:] = np.diff(np.log(close))
    ret = lr[warm:]
    B = s6._family_B(series, warm, ret.tolist(), cost, a)
    if B is None:
        return {"stem": stem, "skipped": "fewer than 2 families"}
    z, scale = obs_arrays(close, warm)
    return {"stem": stem, "a": a, "b": b, "cost": cost, "ret": ret, "z": z, "scale": scale,
            "years": np.array([int(d[:4]) for d in dates]), "dates": dates[a:b],
            "close": close, "warm": warm, "B_family": B["family"],
            "b_net": _rl_charge(B["pos"], ret, cost)}


def qt_job(args) -> dict:
    s, idx = args
    pos, per_seed = qt_arm(s["close"], s["warm"], s["ret"], s["cost"], s["a"], 1000 * idx)
    a, b = s["a"], s["b"]
    net = _rl_charge(pos, s["ret"], s["cost"])
    seed_sr = [s1.sharpe(_rl_charge(p, s["ret"], s["cost"])[a:b].tolist()) for p in per_seed]
    return {"stem": s["stem"], "net": net[a:b], "seed_sr": seed_sr}


_SERIES: List[dict] = []


def _init_series(series: List[dict]) -> None:
    """Pool initializer: the panel reaches each worker once, in memory."""
    global _SERIES
    _SERIES = series


def ppo_job(args) -> dict:
    cutoff, seed, steps, out_dir = args
    path = os.path.join(out_dir, f"ppo_{cutoff}_{seed}")
    return ppo_train(_SERIES, cutoff, seed, steps, path)


def ppo_apply(args) -> dict:
    idxs, models = args
    import torch
    from stable_baselines3 import PPO
    torch.set_num_threads(1)
    series = _SERIES
    out = {}
    cache = {}
    for i in idxs:
        s = series[i]
        mods = models.get(s["test_year"], [])
        if not mods:
            continue
        seeds = []
        for p in mods:
            if p not in cache:
                cache[p] = PPO.load(p, device="cpu")
            seeds.append(ppo_positions(cache[p], s))
        out[s["stem"]] = seeds
    return out


def real_measurement(cache_dir, run_on, seed, workers, steps) -> dict:
    meta = pn.panel_meta(cache_dir, run_on)
    kinds = {r["stem"]: r["kind"] for r in meta["panel"]}
    with ProcessPoolExecutor(max_workers=workers) as ex:
        loaded = list(ex.map(load_one, [(r["stem"], cache_dir, r["cost"]) for r in meta["panel"]],
                             chunksize=2))
    skipped = [x for x in loaded if "skipped" in x]
    series = [x for x in loaded if "skipped" not in x]
    for s in series:
        s["test_year"] = int(s["years"][s["a"]])
    # QT
    with ProcessPoolExecutor(max_workers=workers) as ex:
        qt = {o["stem"]: o for o in ex.map(qt_job, [(s, i) for i, s in enumerate(series)],
                                            chunksize=2)}
    # PPO
    work = tempfile.mkdtemp(prefix="cl1565_ppo_")      # model files only
    slim = [{k: s[k] for k in ("stem", "a", "cost", "ret", "z", "scale", "years", "test_year")}
            for s in series]
    years = sorted({s["test_year"] for s in series})
    jobs = [(y, k + 100 * y, steps, work) for y in years for k in range(1, PPO_SEEDS + 1)]
    with ProcessPoolExecutor(max_workers=workers, initializer=_init_series,
                             initargs=(slim,)) as ex:
        trained = list(ex.map(ppo_job, jobs))
    models: Dict[int, List[str]] = {}
    for t in trained:
        if t["trained"]:
            models.setdefault(t["cutoff"], []).append(t["path"] + ".zip")
    chunks = [list(range(i, len(series), workers)) for i in range(workers)]
    ppo_pos: Dict[str, List[np.ndarray]] = {}
    with ProcessPoolExecutor(max_workers=workers, initializer=_init_series,
                             initargs=(slim,)) as ex:
        for part in ex.map(ppo_apply, [(c, models) for c in chunks]):
            ppo_pos.update(part)
    rows, fallback = [], []
    for s in series:
        a, b = s["a"], s["b"]
        bnet = s["b_net"][a:b]
        q = qt[s["stem"]]
        row = {"stem": s["stem"], "dates": s["dates"], "test_year": s["test_year"],
               "B_family": s["B_family"], "qt_seed_sr": q["seed_sr"],
               "sr": {"B": s1.sharpe(bnet.tolist()), "QT": s1.sharpe(q["net"].tolist())},
               "diff": {"QT": (q["net"] - bnet).round(7).tolist()}}
        if s["stem"] in ppo_pos:
            seeds = ppo_pos[s["stem"]]
            pos = np.mean(seeds, axis=0)
            net = _rl_charge(pos, s["ret"], s["cost"])[a:b]
            row["sr"]["PPO"] = s1.sharpe(net.tolist())
            row["diff"]["PPO"] = (net - bnet).round(7).tolist()
            row["ppo_seed_sr"] = [s1.sharpe(_rl_charge(p, s["ret"], s["cost"])[a:b].tolist())
                                  for p in seeds]
        else:
            row["sr"]["PPO"] = row["sr"]["B"]
            row["diff"]["PPO"] = [0.0] * len(bnet)
            row["ppo_seed_sr"] = None
            fallback.append(s["stem"])
        row["cost"] = {"sr": row["sr"]}
        rows.append(row)
    saved = (pn.ARMS, pn.BAR_T)
    pn.ARMS, pn.BAR_T = ARMS, BAR_T
    try:
        primary = pn.summarise(rows, kinds, seed)
    finally:
        pn.ARMS, pn.BAR_T = saved
    exploratory = {k: ("EXPLORATORY - NOT EDGE: passes the uncorrected 1.645"
                       if primary[k]["t_adj"] >= EXPLORATORY_T else "below the uncorrected bar")
                   for k in ARMS}

    def seed_spread(key):
        v = [float(np.std(r[key], ddof=1)) for r in rows if r.get(key) and len(r[key]) > 1]
        return {"median_sd_across_seeds": float(np.median(v)) if v else None, "n": len(v)}
    return {"N": len(rows), "skipped": skipped, "primary": primary,
            "exploratory_reading": exploratory,
            "seed_variance": {"QT": seed_spread("qt_seed_sr"), "PPO": seed_spread("ppo_seed_sr")},
            "ppo_models": trained, "ppo_fallback_B": fallback,
            "trials": {"QT": f"1 configuration x {QT_SEEDS} seeds per series ({len(rows)} series)",
                       "PPO": f"1 configuration x {PPO_SEEDS} seeds x {len(years)} test-year models",
                       "PPO_models_trained": sum(1 for t in trained if t["trained"]),
                       "programme_arms": 15},
            "per_series": {r["stem"]: {"kind": kinds[r["stem"]], "sr": r["sr"],
                                       "qt_seed_sr": r["qt_seed_sr"],
                                       "ppo_seed_sr": r["ppo_seed_sr"],
                                       "test_year": r["test_year"], "B_family": r["B_family"]}
                           for r in rows}}


# ---------------------------------------------------------------------------
# worlds (the gate)
# ---------------------------------------------------------------------------
def world(rng: np.random.Generator, kind: str, bars: int = WORLD_BARS) -> np.ndarray:
    T = bars + WARMUP
    c = np.empty(T)
    c[0] = 100.0
    lr = np.zeros(T)
    eps = rng.normal(0.0, 0.01, size=T)
    for t in range(1, T):
        drift = 0.0
        if kind == "E" and t - 1 >= 20:
            sd20 = lr[t - 20:t].std(ddof=1)
            up = c[t - 1] > c[t - 21]
            drift = 0.0015 if (up and sd20 <= SD20_Q) else -0.0005
        lr[t] = drift + eps[t]
        c[t] = c[t - 1] * math.exp(lr[t])
    return c


def _w_arrays(c):
    lr = np.zeros(len(c))
    lr[1:] = np.diff(np.log(c))
    ret = lr[WARMUP:]
    sp = s1.spans_of(len(ret))
    return ret, sp["fit"][1], sp["validate"][1]


def _qt_world(args):
    kind, seed = args
    c = world(np.random.default_rng(seed), kind)
    ret, a, b = _w_arrays(c)
    pos, _ = qt_arm(c, WARMUP, ret, LOW_COST, a, seed)
    net = _rl_charge(pos, ret, LOW_COST)[a:b]
    m, sd = float(net.mean()), float(net.std(ddof=1))
    t = m / (sd / math.sqrt(len(net))) if sd > 0 else 0.0
    return {"kind": kind, "test_sr": s1.sharpe(net.tolist()), "t": t}


def k1b_ppo(seed: int, steps: int) -> dict:
    rng = np.random.default_rng(seed + 55)
    series = []
    for k in range(PPO_GATE_SERIES):
        c = world(rng, "E")
        ret, a, b = _w_arrays(c)
        z, scale = obs_arrays(c, WARMUP)
        years = 2000 + np.arange(len(ret)) // 252
        series.append({"stem": f"E{k}", "a": a, "b": b, "cost": LOW_COST, "ret": ret,
                       "z": z, "scale": scale, "years": years})
    cutoff = int(series[0]["years"][series[0]["a"]])
    out_dir = tempfile.mkdtemp(prefix="cl1565_k1b_")
    from stable_baselines3 import PPO
    seeds_sr = []
    for k in range(1, PPO_SEEDS + 1):
        info = ppo_train(series, cutoff, k, steps, os.path.join(out_dir, f"m{k}"))
        model = PPO.load(info["path"] + ".zip", device="cpu")
        srs = []
        for s in series:
            pos = ppo_positions(model, s)
            srs.append(s1.sharpe(_rl_charge(pos, s["ret"], LOW_COST)[s["a"]:s["b"]].tolist()))
        seeds_sr.append(float(np.mean(srs)))
    pos_seeds = sum(1 for x in seeds_sr if x > 0)
    return {"ok": pos_seeds >= 2, "mean_test_sr_by_seed": seeds_sr, "cutoff": cutoff,
            "steps": steps}


K3_CUTS = 20


def k3_causal(seed: int) -> dict:
    """QT: positions through each of K3_CUTS cut bars unchanged when every return
    after that cut is replaced (dated note, prereg: one cut had no bite)."""
    rng = np.random.default_rng(seed)
    c = world(rng, "E")
    ret, a, b = _w_arrays(c)
    p1, _ = qt_arm(c, WARMUP, ret, LOW_COST, a, seed)
    qt_same = True
    cuts = [a + int((b - a) * (k + 0.5) / K3_CUTS) for k in range(K3_CUTS)]
    for t0 in cuts:
        c2 = c.copy()
        shock = np.exp(rng.normal(0, 0.02, size=len(c) - (WARMUP + t0 + 1)))
        c2[WARMUP + t0 + 1:] = c[WARMUP + t0] * np.cumprod(shock)
        ret2, _a, _b = _w_arrays(c2)
        p2, _ = qt_arm(c2, WARMUP, ret2, LOW_COST, a, seed)
        if not np.array_equal(p1[:t0 + 1], p2[:t0 + 1]):
            qt_same = False
            break
    years = 2000 + np.arange(len(ret)) // 252
    s = {"a": a, "years": years}
    cutoff = int(years[a // 2])
    rng_ok = all(int(years[e - 1]) < cutoff for _k, _f, e in train_ranges([s], cutoff))
    return {"ok": qt_same and rng_ok, "QT_through_t0": qt_same, "cuts": K3_CUTS,
            "selector_before_cutoff": rng_ok}


def k4_charge(seed: int) -> dict:
    rng = np.random.default_rng(seed)
    ret = rng.normal(0, 0.01, 500)
    pos = rng.random(500).round(1)
    net = _rl_charge(pos, ret, LOW_COST)
    prev = np.concatenate([[0.0], pos[:-1]])
    expect = ret * prev - (LOW_COST / 2) * np.abs(pos - prev)
    ref = np.array(s1._charge(pos.tolist(), ret.tolist(), LOW_COST))
    err = max(float(np.abs(net - expect).max()), float(np.abs(net - ref).max()))
    return {"ok": err <= 1e-12, "max_err": err}


def run_planted(seed: int, workers: int, steps: int) -> dict:
    jobs = [("E", seed + i) for i in range(E_WORLDS)] + [("N", seed + 10_000 + i) for i in range(N_WORLDS)]
    with ProcessPoolExecutor(max_workers=workers) as ex:
        res = list(ex.map(_qt_world, jobs))
    E = [r["test_sr"] for r in res if r["kind"] == "E"]
    N = [r for r in res if r["kind"] == "N"]
    tE = s1._mean(E) / (s1._sd(E) / math.sqrt(len(E)))
    rej = sum(1 for r in N if r["t"] >= 1.645)
    inv = {"K1": {"ok": s1._mean(E) > 0 and tE >= 2, "mean_test_sr": s1._mean(E), "t": tE},
           "K1b": k1b_ppo(seed, steps),
           "K2": {"ok": s6._binom_ok(rej, len(N)), "rejection": rej / len(N)},
           "K3": k3_causal(seed),
           "K4": k4_charge(seed),
           "K5": {"ok": True, "QT_policies_per_world": QT_SEEDS, "PPO_policies_K1b": PPO_SEEDS}}
    return {"invariants": inv, "green": all(v["ok"] for v in inv.values())}


# ---------------------------------------------------------------------------
# plants
# ---------------------------------------------------------------------------
def _plant_lookahead(lr_full, close, t):
    n = min(t + 1, len(lr_full) - 1)
    return (int(lr_full[n] > 0), int(close[t] > close[t - 5]), int(close[t] > close[t - 20]))


def _plant_leak(years, cutoff):
    return np.ones(len(years), dtype=bool)


def _plant_cost_free(pos, ret, cost):
    prev = np.concatenate([np.zeros(pos.shape[:-1] + (1,)), pos[..., :-1]], axis=-1)
    return ret * prev


PLANTS = {"lookahead": ("_qt_sign_view", _plant_lookahead, "K3"),
          "calendar-leak": ("_year_ok", _plant_leak, "K3"),
          "cost-free": ("_rl_charge", _plant_cost_free, "K4")}


def run_plant(name: str, seed: int) -> dict:
    attr, fn, inv = PLANTS[name]
    mod = sys.modules[__name__]
    saved = getattr(mod, attr)
    setattr(mod, attr, fn)
    try:
        r = k3_causal(seed) if inv == "K3" else k4_charge(seed)
    finally:
        setattr(mod, attr, saved)
    return {"plant": name, "invariant": inv, "result": r, "red": not r["ok"]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--all-plants", action="store_true")
    for name in PLANTS:
        ap.add_argument(f"--plant-{name}", action="store_true")
    ap.add_argument("--real", action="store_true")
    ap.add_argument("--cache-dir")
    ap.add_argument("--run-on")
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    payload = {"R24": R24, "seed": a.seed, "workers": a.workers}
    code = 0
    chosen = [n for n in PLANTS if a.all_plants or getattr(a, "plant_" + n.replace("-", "_"))]
    if a.real:
        if not (a.cache_dir and a.run_on):
            ap.error("--real needs --cache-dir and --run-on")
        payload["run_on"] = a.run_on
        payload["real"] = real_measurement(a.cache_dir, a.run_on, a.seed, a.workers, PPO_STEPS)
    elif chosen:
        payload["plants"] = [run_plant(n, a.seed) for n in chosen]
        code = 0 if all(p["red"] for p in payload["plants"]) else 1
    else:
        payload["planted"] = run_planted(a.seed, a.workers, PPO_GATE_STEPS)
        code = 0 if payload["planted"]["green"] else 1
    text = json.dumps(payload, indent=1, sort_keys=True, default=str)
    if a.out:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(text, a.out)
    if a.real:
        r = payload["real"]
        print(json.dumps({k: r[k] for k in ("N", "primary", "exploratory_reading",
                                            "seed_variance", "trials")}, indent=1, default=str))
    else:
        print(text)
    return code


if __name__ == "__main__":
    sys.exit(main())
