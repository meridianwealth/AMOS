"""F05 SPAWN-ROUTE-AND-EDGE-MAP — the gate (faults CL-42, CL-43, CL-56, CL-143).

    py -3.14 scripts/mc_f05_spawn_route.py                      # GREEN expected
    py -3.14 scripts/mc_f05_spawn_route.py --plant-default-route   # must go RED
    py -3.14 scripts/mc_f05_spawn_route.py --plant-shut-admitted   # must go RED
    py -3.14 scripts/mc_f05_spawn_route.py --plant-prose-route     # must go RED
    py -3.14 scripts/mc_f05_spawn_route.py --plant-table-edited    # must go RED
    py -3.14 scripts/mc_f05_spawn_route.py --plant-raise           # must go RED
    py -3.14 scripts/mc_f05_spawn_route.py --out artifacts/<folder>/result.json

WORLDS. Each world is one creation day: `n` strategies born through the REAL
`spawn()` into a temporary pool by routes drawn from the OPEN set (the sweep
heavy, the three ruled routes and the harness light), each carrying an F20
estimate (a random map over two or three regime cells); `k` further callers
try a SHUT, an UNRULED, an unlisted or a blank route; `m` version-1 rows (no
`route` key, as the 39,838 live spawn rows are) are planted into the same
pool first; `r` of the born strategies are re-spawned, and one re-spawn tries
to change its route.

INVARIANTS (every world, every seed; a fail is the world's number)
  I1  every spawn row this run wrote carries `route` as a KEY naming a route
      of `route-v1` — nothing is parsed from prose
  I2  `creation_route.fold_pool` reproduces the planted counts per route
      exactly, and the `m` planted rows read UNRECORDED, never a route
  I3  every SHUT / UNRULED / unlisted / blank attempt is REFUSED, the message
      names the route and its status, and the pool gains no row for it
  I3b a call that passes NO route is refused (there is no default)
  I4  the frozen record's `regime_weight_values` equals the estimate passed,
      cell for cell, and `w_form` is what the caller passed
  I5  a re-spawn carries its predecessor's route; the one that tries to
      change it is refused
  I6  mech-v3: every EFFECT name CL-143 measured (the sixteen of 2026-10-08)
      has a ruled mechanism, and v1's seventeen plus v2's one entry read
      exactly as pinned. The first UNRECORDED run of this gate asked the
      stronger question — every family the loop's EFFECTS spawns, under the
      JUDGE's key (the rule's family) — and found nine unresolved: six
      effects whose rule is named differently (ts_momentum, stretch_reversion,
      rsi_reversion, vrp_timing, low_vol_rank) and four F04 aux families with
      no entry under any name. That is a ruling (a versioned governance
      entry), logged through the fault door and reported by name in the REAL
      LEG; it is not folded into I6, so the gate neither hides it nor fails
      on a question Hussain has not answered.
      *Same day, after addendum 779 (CL-310 RULED, mech-v4 "accepted"):* the
      stronger question IS ruled now, so I6 also requires every family under
      the JUDGE's key to resolve and v3's two entries to read as pinned
  I7  `multi_spawn_permitted` on an unlisted family RETURNS a refusal and
      never raises (the module's docstring, CL-143's check half);
      `mechanism_of` still raises (the judge's contract)
  I8  two runs on the same seed give the same report digest

PLANTS (R24 — each must go RED on at least one invariant, on the SAME worlds)
  --plant-default-route   a caller without a route is stamped `sweep`, as a
                          default in the signature would do it (I3b)
  --plant-shut-admitted   the door ignores status (I3)
  --plant-prose-route     the route goes into `basis` prose and not the key —
                          the record as it was before this fold (I1, I2)
  --plant-table-edited    v3 EDITS a v1 entry instead of adding (I6)
  --plant-raise           `multi_spawn_permitted` propagates the raise — the
                          behaviour before the check repair (I7)

REAL LEG (no plant): the live pool folded by route (every spawn row
UNRECORDED today), the judged rows' `mechanism` key presence, and the loop's
EFFECTS coverage under the ruled table as it stands and as it stood at v2.

R24: the literal below. The report goes through `gate_report.write_report`
(scratch) or `write_record` (`--out`, never over a committed record).
"""
from __future__ import annotations

import argparse
import ast
import contextlib
import datetime as _dt
import hashlib
import json
import os
import random
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.governance import gate_report                    # noqa: E402
from adaptive_apex.research import creation_route as cr             # noqa: E402
from adaptive_apex.research import family_mechanism as fm           # noqa: E402
from adaptive_apex.research import spawn as sp                      # noqa: E402
from adaptive_apex.research import trial_registry as tr             # noqa: E402

R24 = {
    "red": ["--plant-default-route: a caller without a route is stamped `sweep` (I3b)",
            "--plant-shut-admitted: the door ignores a route's status (I3)",
            "--plant-prose-route: the route is written into `basis` prose and not as the row's key (I1, I2)",
            "--plant-table-edited: mech-v3 edits a v1 entry instead of adding (I6)",
            "--plant-raise: `multi_spawn_permitted` propagates MechanismMisuse (I7)"],
    "green": ["the shipped door, record and table on the same worlds: I1-I8 hold on every world"],
    "same_path": "the same drawn worlds, born through the real spawn() into the same temporary pool, read back "
                 "through the real trial_registry.read and creation_route.fold_pool, with one mechanism substituted",
    "seeds": {"fixed": [5, 143], "fresh": "the run day"},
}

OPEN_WEIGHTS = [(cr.SWEEP, 70), (cr.UU_LEAD, 8), (cr.HOLD_PREMIUM, 8),
                (cr.BUCKET_VERDICT, 8), (cr.HARNESS, 6)]
BAD_ROUTES = [cr.REGIME_CONDITIONED, cr.RE_ENTRY, cr.POOLED_FIT, cr.ENSEMBLE,
              cr.RISK_REWARD_VARIANT, "telepathy", "", cr.UNRECORDED]
E = {"E9_entry": "x", "E10_exit": "y", "E11_holding": "n", "E12_lookback": "20",
     "E13_sizing": "full notional long/flat (w_form flat)", "E14_benchmark": "hold"}
V1_V2 = {
    "trend": "time_series", "breakout": "time_series", "ma_cross": "time_series",
    "ma_crossover": "time_series", "faber_sma": "time_series", "macd": "time_series",
    "hull_ma": "time_series", "bollinger_squeeze": "time_series", "log_corridor": "time_series",
    "dead_cat": "time_series", "short_term_reversal": "time_series", "seasonality": "time_series",
    "value": "time_series", "low_volatility": "time_series", "martingale_dca": "time_series",
    "divergence": "time_series", "buy_and_hold": "time_series", "cs_momentum": "cross_sectional",
}
#: mech-v3's two (addendum 759), pinned once v4 landed above them.
V3 = {"stoch_rsi": "time_series", "vcp": "time_series"}
LOOP = os.path.join(REPO, "scripts", "loop_background.py")
#: CL-143's sixteen, by EFFECT name, as the row measured them on 2026-10-08.
CL143_SIXTEEN = ("trend", "value", "seasonality", "short_term_reversal", "breakout",
                 "faber_sma", "ma_crossover", "stoch_rsi", "bollinger_squeeze", "macd",
                 "hull_ma", "log_corridor", "vcp", "divergence", "dead_cat", "martingale_dca")


def effects_pairs() -> list:
    """(effect, family) as the loop spawns them."""
    tree = ast.parse(open(LOOP, encoding="utf-8").read())
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == "EFFECTS" for t in node.targets):
            return [ast.literal_eval(elt) for elt in node.value.elts]
    raise RuntimeError("EFFECTS not found")


# ---- plants ------------------------------------------------------------------
@contextlib.contextmanager
def plant(name: str):
    """Substitute ONE mechanism for the duration of a run; restore after."""
    saved = {}
    try:
        if name == "default_route":
            real = sp.spawn

            def defaulted(pool, **kw):
                kw.setdefault("route", cr.SWEEP)
                if not kw["route"]:
                    kw["route"] = cr.SWEEP
                return real(pool, **kw)
            saved["spawn"] = sp.spawn
            sp.spawn = defaulted
        elif name == "shut_admitted":
            saved["admit"] = cr.admit
            cr.admit = lambda name, *, family=None: cr.route_of(name) if name in cr.ROUTES else cr.ROUTES[cr.SWEEP]
        elif name == "prose_route":
            saved["_append"] = tr._append

            def prose(path, row):
                row = dict(row)
                row["basis"] = f"{row['basis']}; route {row.get('route')}"
                row = {k: row[k] for k in tr.RECORD_FIELDS}
                with open(path, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            tr._append = prose
        elif name == "table_edited":
            saved["table"] = dict(fm.FAMILY_MECHANISM)
            fm.FAMILY_MECHANISM["ma_cross"] = "cross_sectional"
        elif name == "raise":
            saved["msp"] = fm.multi_spawn_permitted

            def raising(family, *, pooled_conventions_ruled):
                mech, version = fm.mechanism_of(family)
                return saved["msp"](family, pooled_conventions_ruled=pooled_conventions_ruled)
            fm.multi_spawn_permitted = raising
        yield
    finally:
        if "spawn" in saved:
            sp.spawn = saved["spawn"]
        if "admit" in saved:
            cr.admit = saved["admit"]
        if "_append" in saved:
            tr._append = saved["_append"]
        if "table" in saved:
            fm.FAMILY_MECHANISM.clear()
            fm.FAMILY_MECHANISM.update(saved["table"])
        if "msp" in saved:
            fm.multi_spawn_permitted = saved["msp"]


# ---- worlds ------------------------------------------------------------------
def _draw_route(rng: random.Random) -> str:
    total = sum(w for _, w in OPEN_WEIGHTS)
    x = rng.uniform(0, total)
    for r, w in OPEN_WEIGHTS:
        x -= w
        if x <= 0:
            return r
    return cr.SWEEP


def _f20(rng: random.Random) -> dict:
    cells = rng.sample(["calm", "volatile", "trend", "range"], rng.choice([2, 3]))
    weights = {c: round(rng.uniform(0.2, 0.9), 4) for c in cells}
    return {"window_kind": "in_sample", "weights": weights,
            "cells": {c: {"observations": rng.randint(30, 400), "edge_probability": weights[c],
                          "reason": ""} for c in cells},
            "use": "F20: recorded, not acted on"}


def _v1_row(i: int) -> dict:
    row = {k: None for k in tr.RECORD_FIELDS}
    row.update(event="REGISTERED", trial_id=f"OLD-{i:04d}", date="2026-09-01",
               trial_type="episode", strategy_id=f"OLD-{i:04d}", family="trend",
               basis="spawned from shape 'trend' via shape-family-map-1 (cutoff 2026-08-25); "
                     "origin mechanism-cited: background sweep; screen S; tier known_known",
               retrospective=False)
    return row


def run_world(rng: random.Random, i: int, pool: str) -> dict:
    n = rng.randint(12, 48)
    k = rng.randint(3, 10)
    m = rng.randint(0, 12)
    fails = {}
    with open(pool, "w", encoding="utf-8") as fh:
        for j in range(m):
            fh.write(json.dumps(_v1_row(j)) + "\n")
    planted = {}
    born = []
    for j in range(n):
        route = _draw_route(rng)
        f20 = _f20(rng)
        w_form = rng.choice(["flat", "flat", "flat", "volatility-scaled"])
        s = sp.spawn(pool, strategy_id=f"W{i}-S{j:03d}", spawned_on="2026-10-17", shape="breakout",
                     convention_cutoff="2026-08-25", instrument=f"X{j % 7}", bar_size="1d",
                     origin="lab-found", origin_reference="gate world; screen G", mechanism_stated=True,
                     e_fields=dict(E), route=route, regime_weight_values=f20, w_form=w_form)
        planted[route] = planted.get(route, 0) + 1
        born.append((s, f20, w_form))
        # I4
        if s.regime_weight_values != f20 or s.w_form != w_form:
            fails.setdefault("I4", []).append(j)
    # I3 / I3b — attempts
    refused = 0
    for j in range(k):
        bad = rng.choice(BAD_ROUTES)
        before = sum(1 for _ in open(pool, encoding="utf-8"))
        try:
            sp.spawn(pool, strategy_id=f"W{i}-B{j:03d}", spawned_on="2026-10-17", shape="breakout",
                     convention_cutoff="2026-08-25", instrument="Y", bar_size="1d", origin="lab-found",
                     origin_reference="gate world; screen G", mechanism_stated=True, e_fields=dict(E),
                     route=bad)
            fails.setdefault("I3", []).append(f"{bad!r} admitted")
        except sp.SpawnRefused as exc:
            msg = str(exc)
            status = cr.ROUTES[bad].status if bad in cr.ROUTES else None
            if bad in cr.ROUTES and (bad not in msg or status not in msg):
                fails.setdefault("I3", []).append(f"{bad!r} refused without its name/status")
            elif bad not in cr.ROUTES and bad and "route-v1" not in msg:
                fails.setdefault("I3", []).append(f"{bad!r} refused without the version")
            refused += 1
        after = sum(1 for _ in open(pool, encoding="utf-8"))
        if after != before:
            fails.setdefault("I3", []).append(f"{bad!r} wrote a row")
    try:
        sp.spawn(pool, strategy_id=f"W{i}-NOROUTE", spawned_on="2026-10-17", shape="breakout",
                 convention_cutoff="2026-08-25", instrument="Y", bar_size="1d", origin="lab-found",
                 origin_reference="gate world; screen G", mechanism_stated=True, e_fields=dict(E))
        fails.setdefault("I3b", []).append("a call without a route was admitted")
    except (sp.SpawnRefused, TypeError):
        pass
    # I5 — respawns
    r = rng.randint(1, max(1, n // 6))
    for j in range(r):
        s, f20, _ = born[rng.randrange(n)]
        rs = sp.respawn(pool, predecessor=s, new_strategy_id=f"{s.strategy_id}-R{j}", spawned_on="2026-10-18")
        planted[s.route] = planted.get(s.route, 0) + 1
        if rs.route != s.route or rs.regime_weight_values != f20:
            fails.setdefault("I5", []).append(s.strategy_id)
    s0 = born[0][0]
    other = next(x for x in cr.CREATION_ROUTES if x != s0.route and cr.ROUTES[x].status == cr.OPEN)
    try:
        sp.respawn(pool, predecessor=s0, new_strategy_id=f"{s0.strategy_id}-RX", spawned_on="2026-10-18",
                   route=other)
        fails.setdefault("I5", []).append("a respawn changed its route")
    except sp.SpawnRefused:
        pass
    # I1 / I2 — the rows and the fold
    rows = [json.loads(l) for l in open(pool, encoding="utf-8") if l.strip()]
    new_rows = [x for x in rows if not str(x.get("trial_id", "")).startswith("OLD-")
                and x.get("event") == "REGISTERED"]
    bad_rows = [x["trial_id"] for x in new_rows if "route" not in x or x["route"] not in cr.ROUTES]
    if bad_rows:
        fails.setdefault("I1", []).append(len(bad_rows))
    fold = cr.fold_pool(pool)
    if fold["by_route"] != planted or fold[cr.UNRECORDED] != m:
        fails.setdefault("I2", []).append({"fold": fold["by_route"], "planted": planted,
                                           "unrecorded": fold[cr.UNRECORDED], "m": m})
    # I6 — the table: CL-143's sixteen ruled, v1/v2/v3 unchanged, and (since
    # addendum 779 ruled mech-v4) every family under the JUDGE's key resolves
    missing = [e for e in CL143_SIXTEEN if e not in fm.FAMILY_MECHANISM]
    missing += [f for _, f in effects_pairs() if f not in fm.FAMILY_MECHANISM]
    edited = [f for f, mech in {**V1_V2, **V3}.items() if fm.FAMILY_MECHANISM.get(f) != mech]
    if missing or edited:
        fails.setdefault("I6", []).append({"missing": missing, "edited": edited})
    # I7 — the check half
    for j in range(5):
        name = "unlisted_" + "".join(rng.choice("abcdefgh") for _ in range(6))
        try:
            ok, why = fm.multi_spawn_permitted(name, pooled_conventions_ruled=True)
            if ok or "no mechanism ruled" not in why:
                fails.setdefault("I7", []).append(f"{name}: {ok} {why[:60]}")
        except fm.MechanismMisuse:
            fails.setdefault("I7", []).append(f"{name}: raised")
        try:
            fm.mechanism_of(name)
            fails.setdefault("I7", []).append(f"{name}: mechanism_of did not raise")
        except fm.MechanismMisuse:
            pass
    return {"world": i, "n": n, "k": k, "m": m, "r": r, "refused": refused,
            "planted": planted, "fails": fails}


def run_worlds(plant_name, seed: int, n_worlds: int) -> dict:
    rng = random.Random(seed)
    n_fails = {}
    counts = {"worlds": 0, "spawns": 0, "attempts": 0, "v1_rows": 0, "respawns": 0}
    ctx = plant(plant_name) if plant_name else contextlib.nullcontext()
    with tempfile.TemporaryDirectory(prefix="mc_f05_") as td, ctx:
        for i in range(n_worlds):
            w = run_world(rng, i, os.path.join(td, f"pool_{i}.jsonl"))
            counts["worlds"] += 1
            counts["spawns"] += w["n"]
            counts["attempts"] += w["k"]
            counts["v1_rows"] += w["m"]
            counts["respawns"] += w["r"]
            for inv in w["fails"]:
                n_fails[inv] = n_fails.get(inv, 0) + 1
    digest = hashlib.sha1(json.dumps({"seed": seed, "counts": counts, "n_fails": n_fails},
                                     sort_keys=True).encode()).hexdigest()[:12]
    return {"seed": seed, "counts": counts, "n_fails": n_fails, "digest": digest}


# ---- the real leg ------------------------------------------------------------
def real_leg() -> dict:
    pool = os.path.join(REPO, "data", "trials", "kc4_pool.jsonl")
    fold = cr.fold_pool(pool)
    judged = {"rows": 0, "mechanism_key": 0, "mechanism_none": 0, "route_key": 0,
              "regime_weights_in_sample": 0}
    for name in ("bg_passes.jsonl", "bg_failures.jsonl"):
        p = os.path.join(REPO, "data", "loop_state", name)
        if not os.path.isfile(p):
            continue
        with open(p, "rb") as fh:
            for raw in fh:
                try:
                    row = json.loads(raw)
                except ValueError:
                    continue
                judged["rows"] += 1
                if "mechanism" in row:
                    judged["mechanism_key"] += 1
                    if (row["mechanism"] or {}).get("mechanism") is None:
                        judged["mechanism_none"] += 1
                if "route" in row:
                    judged["route_key"] += 1
                if "regime_weights_in_sample" in row:
                    judged["regime_weights_in_sample"] += 1
    pairs = effects_pairs()
    effects = [e for e, _ in pairs]
    fams = [f for _, f in pairs]
    v2_table = set(V1_V2)
    return {"pool": {k: fold[k] for k in ("spawn_rows", "by_route", cr.UNRECORDED)},
            "judged_rows": judged,
            "effects": {"pairs": len(pairs), "version": fm.MECHANISM_VERSION,
                        # CL-143's own measure: by EFFECT name
                        "by_effect": {"ruled_at_v2": sum(1 for e in effects if e in v2_table),
                                      "ruled_now": sum(1 for e in effects if e in fm.FAMILY_MECHANISM),
                                      "unlisted_at_v2": [e for e in effects if e not in v2_table],
                                      "unlisted_now": [e for e in effects if e not in fm.FAMILY_MECHANISM]},
                        # the JUDGE's key: `G5Annotation(edge_class=family)` — the rule's family
                        "by_judge_key": {"ruled_now": sum(1 for f in fams if f in fm.FAMILY_MECHANISM),
                                         "unresolved": [f for f in fams if f not in fm.FAMILY_MECHANISM],
                                         "note": "a family here reads mechanism None at the judge although "
                                                 "its EFFECT may be ruled under another name — the "
                                                 "two-owner finding logged through the fault door"}},
            "routes": cr.statuses()}


# ---- main --------------------------------------------------------------------
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--worlds", type=int, default=200)
    ap.add_argument("--out", default=None)
    ap.add_argument("--no-real", action="store_true")
    for p in ("default-route", "shut-admitted", "prose-route", "table-edited", "raise"):
        ap.add_argument(f"--plant-{p}", action="store_true")
    a = ap.parse_args()
    plants = ("default_route", "shut_admitted", "prose_route", "table_edited", "raise")
    plant_name = next((p for p in plants if getattr(a, f"plant_{p}")), None)
    seeds = [a.seed] if a.seed is not None else list(R24["seeds"]["fixed"]) + [
        int(_dt.date.today().strftime("%Y%m%d"))]
    runs = [run_worlds(plant_name, s, a.worlds) for s in seeds]
    # I8 — determinism on the first fixed seed
    twice = run_worlds(plant_name, seeds[0], a.worlds)
    deterministic = twice["digest"] == runs[0]["digest"]
    ok = all(sum(r["n_fails"].values()) == 0 for r in runs) and deterministic
    report = {"gate": "mc_f05_spawn_route", "rule": plant_name or "shipped", "plant": plant_name,
              "seeds": seeds, "runs": runs, "I8_deterministic": deterministic, "R24": R24,
              "verdict": ("GREEN" if ok else "RED") + (f" (plant {plant_name})" if plant_name else "")}
    if not plant_name and not a.no_real:
        report["real"] = real_leg()
    text = json.dumps(report, indent=1, default=str)
    path = gate_report.write_record(text, os.path.abspath(a.out)) if a.out else \
        gate_report.write_report(report, "mc_f05_spawn_route")
    print(report["verdict"], "->", path)
    for r in runs:
        print(json.dumps({"seed": r["seed"], "counts": r["counts"], "n_fails": r["n_fails"],
                          "digest": r["digest"]}))
    if "real" in report:
        print(json.dumps(report["real"], default=str)[:900])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
