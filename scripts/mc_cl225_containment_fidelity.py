"""CL-225 gate — T2's cost containment reads its lower side and a flat fee's
hidden spread error, and still decides exactly as before.

What it proves, and how each leg can come out the other way (R24): every leg
runs the SHIPPED reading (`containment.fidelity_reading`, checked numerically
against the vectorised copy used for speed) on a healthy twin that must stay
GREEN and on plants — the same path with exactly one thing made wrong — that
must go RED. The verdict line counts the plants that actually ran.

The decision rule is research/R-CL225-containment-fidelity.md §0, fixed before
this script first ran.

LEGS
  G   GATE NO-OP: (c)'s verdict through the shipped `contain_cost`, with and
      without the reading's inputs, at every sampled look of every world and
      every real row, and against the formula HEAD shipped. Plant: a gate
      that lets the reading decide (contained AND not OVERSTATED).
  V   VALIDITY, ALL-IN: at k = 1 the reading EVER says OVERSTATED <= 0.05 and
      EVER says UNDERSTATED <= 0.05 within 480 fills, re-asked every fill,
      in every world. Power at k = 0.5, 0.67 (OVERSTATED) and 2, 3
      (UNDERSTATED) reported. The fixed-n width re-asked every fill was
      pre-registered as this leg's plant and did NOT go RED at the +/-50%
      band (research note §4, departure 2): it is reported, never counted.
  U   VALIDITY, UNCERTAIN: the same bounds on the uncertain level at k_u = 1
      over flat shares 0 .. 0.97; power to say UNDERSTATED at k_u = 3 (the
      row's 3x spread error) beside how often (c) contains that same world.
      Plant: the skew domain (Cochran's n > 25 g1^2) removed. Sensitivity
      arm, deciding nothing: Kohavi et al.'s 355 g1^2 in its place.
  R   THE REAL ROWS: every T2 row carrying a deployed dial today, its flat
      split from the registry, at decision 3's sd 2 and 5 bps.
  S   SAID: an overstated registry (k = 0.5) is READ OVERSTATED on the
      shipped record; plant: the record without the reading. A 3x spread
      error on AMD's flat share is READ UNDERSTATED; plant: the uncertain
      level computed on the all-in sample.

DETERMINISM: fixed seeds below plus the run day as the fresh seed; no clock
read inside a leg. Run twice and diff `digest`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.testing import containment as ct  # noqa: E402

R24 = {
    "red": [
        "G a gate that lets the reading decide: (c) moves on an overstated registry",
        "U the skew domain removed: a correct uncertain model is falsely read OVERSTATED",
        "S the record without the reading: an overstated registry is never said",
        "S the uncertain level on the all-in sample: AMD's 3x spread error is not read",
    ],
    "green": [
        "G the shipped contain_cost: (c) identical with and without the reading",
        "V/U the shipped domain and width: a correct model falsely read <= 5% per side",
        "S the shipped record: an overstated registry reads OVERSTATED",
        "S the shipped uncertain level: AMD's 3x spread error reads UNDERSTATED",
    ],
    "same_path": ("each plant runs the shipped reading or gate of its twin with one "
                  "thing made wrong: G's plant is the same verdicts with the reading "
                  "allowed to veto; U's plant is the same paths with the skew "
                  "domain dropped; S's plants are the same fills read without the fidelity "
                  "block, and with the flat left in the uncertain sample"),
    # NOT dates: a fixed seed spelled as a date collided with the run day's
    # fresh seed on the day it was written and silently replaced it
    "seeds": {"fixed": [2251014, 2251015], "fresh": "the run day"},
}

ARTIFACT_DIR = REPO / "artifacts" / "cl225_containment_fidelity_2026-10-14"
ARTIFACT = ARTIFACT_DIR / "mc_cl225_containment_fidelity.json"

#: research/R-CL225-containment-fidelity.md §0, fixed before this ran.
H = 480
FLOOR = ct.FLOOR_N
MARGIN = ct.COST_MARGIN
FAMILIES = ("normal", "t3", "lognormal")
REL_SD = (0.25, 0.50, 1.00, 2.00)
K_OVER = (0.50, 0.67)
K_UNDER = (2.00, 3.00)
PHI = (0.0, 0.50, 0.75, 0.97)
D_BPS = 10.0
ABS_SD_BPS = (2.0, 5.0)
#: Kohavi, Deng, Longbotham & Xu (KDD 2014) rule 7: 355 x skewness^2, a
#: per-tail criterion for a t-interval — the sensitivity arm only.
KOHAVI_COEF = 355.0
REL_SD_U = (0.25, 1.00)
FALSE_MAX = 0.05
PATHS = 2000


def _noise(rng, family, shape):
    if family == "normal":
        return rng.standard_normal(shape)
    if family == "t3":
        return rng.standard_t(3, shape) / math.sqrt(3.0)   # unit variance
    raise ValueError(family)


def _draw(rng, family, mean, sd, paths, h):
    """Samples with the given mean and sd; lognormal is right-skewed and
    mean-matched (positive mean only)."""
    if family == "lognormal":
        sig = math.sqrt(math.log(1.0 + (sd / mean) ** 2))
        return mean * np.exp(sig * rng.standard_normal((paths, h)) - sig * sig / 2.0)
    return mean + sd * _noise(rng, family, (paths, h))


def _running(x):
    n = np.arange(1, x.shape[1] + 1, dtype=float)
    cs = np.cumsum(x, axis=1)
    cs2 = np.cumsum(x * x, axis=1)
    mean = cs / n
    with np.errstate(invalid="ignore", divide="ignore"):
        var = np.where(n > 1, (cs2 - n * mean * mean) / (n - 1), 0.0)
    return n, mean, np.maximum(var, 0.0)


def _running_g1(x):
    """The sample skewness at every look (the shipped moment form)."""
    n = np.arange(1, x.shape[1] + 1, dtype=float)
    s1 = np.cumsum(x, axis=1) / n
    s2 = np.cumsum(x * x, axis=1) / n
    s3 = np.cumsum(x ** 3, axis=1) / n
    m2 = np.maximum(s2 - s1 * s1, 0.0)
    m3 = s3 - 3.0 * s1 * s2 + 2.0 * s1 ** 3
    with np.errstate(invalid="ignore", divide="ignore"):
        g1 = np.where(m2 > 0, m3 / np.power(m2, 1.5), 0.0)
    return n, g1


def _uniform_hw(var, n):
    rho = 1.0 / ct.RHO_TUNE_N
    inner = (2.0 * (n * rho + 1.0)) / (n * n * rho)
    return np.sqrt(var * inner * np.log(np.sqrt(n * rho + 1.0) / ct.ALPHA))


def _fixed_hw(var, n):
    return ct.Z_95 * np.sqrt(var / n)


def _states(x, model, width=_uniform_hw, domain=True, coef=None):
    """Per path and look: (under, over) booleans at n >= FLOOR and, unless
    the plant drops it, inside the shipped domain n > 25 g1^2 (`coef`
    overrides the coefficient for the sensitivity arm only)."""
    n, m, v = _running(x)
    hw = width(v, n)
    lo, hi = m - hw, m + hw
    ok = n >= FLOOR
    if domain:
        _, g1 = _running_g1(x)
        c = ct.DOMAIN_SKEW_COEF if coef is None else coef
        ok = ok & (n > c * g1 * g1)
    under = (lo > (1.0 + MARGIN) * model) & ok
    over = (hi < model / (1.0 + MARGIN)) & ok
    return under, over, (m, hw, n)


def _first(mask):
    any_ = mask.any(axis=1)
    return np.where(any_, mask.argmax(axis=1), -1)


def _p(mask_any):
    return float(np.mean(mask_any))


def _median_first(mask):
    f = _first(mask)
    f = f[f >= 0]
    return int(np.median(f) + 1) if f.size else None


def _shipped_agrees(x, model, under, over, picks=((0, 29), (1, 59), (2, 479), (3, 200))):
    """The vectorised states ARE the shipped reading's (checked, not assumed)."""
    for p, j in picks:
        r = ct.fidelity_reading(list(x[p, :j + 1]), model_bps=model, level="check")
        want = (ct.UNDERSTATED if under[p, j] else ct.OVERSTATED if over[p, j] else None)
        if want is not None and r["state"] != want:
            return False
        if want is None and r["state"] in (ct.UNDERSTATED, ct.OVERSTATED):
            return False
    return True


# ---------------------------------------------------------------- leg V
def leg_v(seed):
    rng = np.random.default_rng(seed)
    rows, agree, plant_false = [], True, 0.0
    for fam in FAMILIES:
        for s in REL_SD:
            x = _draw(rng, fam, 1.0, s, PATHS, H)
            u, o, _ = _states(x, 1.0)
            agree = agree and _shipped_agrees(x, 1.0, u, o)
            uf, of_, _ = _states(x, 1.0, width=_fixed_hw)
            row = {"family": fam, "rel_sd": s,
                   "k1_ever_over": _p(o.any(axis=1)), "k1_ever_under": _p(u.any(axis=1)),
                   "plant_fixed_width_ever_false": _p((uf | of_).any(axis=1))}
            plant_false = max(plant_false, row["plant_fixed_width_ever_false"])
            for k in K_OVER:
                y = _draw(rng, fam, k, s, PATHS, H)
                _, o2, _ = _states(y, 1.0)
                row[f"k{k:g}_over_by_H"] = _p(o2.any(axis=1))
                row[f"k{k:g}_median_fills"] = _median_first(o2)
            for k in K_UNDER:
                y = _draw(rng, fam, k, s * k, PATHS, H)
                u2, _, _ = _states(y, 1.0)
                row[f"k{k:g}_under_by_H"] = _p(u2.any(axis=1))
            rows.append(row)
    worst = max(max(r["k1_ever_over"], r["k1_ever_under"]) for r in rows)
    return {"rows": rows, "worst_false": worst, "shipped_agrees": agree,
            "valid": worst <= FALSE_MAX, "plant_fixed_width_worst_false": plant_false,
            "plant_red": plant_false > FALSE_MAX}


# ---------------------------------------------------------------- leg U
def _contained_any(allin, d):
    n, m, v = _running(allin)
    hw = _uniform_hw(v, n)
    return ((np.abs(m) + hw <= (1.0 + MARGIN) * d) & (n >= FLOOR)).any(axis=1)


def leg_u(seed):
    rng = np.random.default_rng(seed)
    rows, agree = [], True
    for phi in PHI:
        f = phi * D_BPS
        u_model = D_BPS - f
        sds = [("abs", s) for s in ABS_SD_BPS] + [("rel", r * u_model) for r in REL_SD_U]
        for kind, sd in sds:
            for fam in FAMILIES:
                r1 = _draw(rng, fam, u_model, sd, PATHS, H)
                uu, oo, _ = _states(r1, u_model)
                agree = agree and _shipped_agrees(r1, u_model, uu, oo)
                pu, po, _ = _states(r1, u_model, domain=False)
                fu, fo, _ = _states(r1, u_model, width=_fixed_hw)
                row = {"phi": phi, "sd_kind": kind, "sd_bps": round(sd, 4), "family": fam,
                       "ku1_ever_over": _p(oo.any(axis=1)),
                       "ku1_ever_under": _p(uu.any(axis=1)),
                       "plant_no_domain_ever_false": _p((pu | po).any(axis=1)),
                       "plant_fixed_width_ever_false": _p((fu | fo).any(axis=1))}
                r3 = _draw(rng, fam, 3.0 * u_model, sd, PATHS, H)
                u3, _, _ = _states(r3, u_model)
                row["ku3_under_by_H"] = _p(u3.any(axis=1))
                row["ku3_median_fills"] = _median_first(u3)
                # sensitivity arm, deciding nothing: Kohavi et al. 2014's
                # per-tail t-interval rule, 355 s^2, in place of Cochran's 25
                ku_, ko_, _ = _states(r1, u_model, coef=KOHAVI_COEF)
                k3_, _, _ = _states(r3, u_model, coef=KOHAVI_COEF)
                row["kohavi_ku1_ever_false"] = _p((ku_ | ko_).any(axis=1))
                row["kohavi_ku3_under_by_H"] = _p(k3_.any(axis=1))
                row["ku3_gate_contained_ever"] = _p(_contained_any(f + r3, D_BPS))
                rh = _draw(rng, fam, 0.5 * u_model, sd, PATHS, H)
                _, oh, _ = _states(rh, u_model)
                row["ku0.5_over_by_H"] = _p(oh.any(axis=1))
                rows.append(row)
    worst = max(max(r["ku1_ever_over"], r["ku1_ever_under"]) for r in rows)
    bad = [r for r in rows if max(r["ku1_ever_over"], r["ku1_ever_under"]) > FALSE_MAX]
    pd_ = max(r["plant_no_domain_ever_false"] for r in rows)
    pf_ = max(r["plant_fixed_width_ever_false"] for r in rows)
    return {"rows": rows, "worst_false": worst, "invalid_worlds": bad,
            "shipped_agrees": agree, "valid": not bad,
            "plant_no_domain_worst_false": pd_, "plant_no_domain_red": pd_ > FALSE_MAX,
            "plant_fixed_width_worst_false": pf_}


# ---------------------------------------------------------------- leg R
def real_rows(status_path=REPO / "data" / "tester" / "t2_status.json"):
    """Every T2 row carrying a deployed dial, with its flat split re-read
    from the registry at the deployed notional (the runner's own route)."""
    from adaptive_apex.testing.cost_dial import CostDial, resolve_cost_dial
    sys.path.insert(0, str(REPO / "scripts"))
    from t2_live_run import _price_of  # noqa: E402
    st = json.loads(status_path.read_text(encoding="utf-8"))
    out = []
    for sid, v in sorted(st["status"].items()):
        cost = v.get("cost") or {}
        dial = cost.get("dial") or {}
        dep = (cost.get("deployed") or {}).get("dial_at_deployed") or {}
        inst = dial.get("instrument")
        if not dep or not inst:
            continue
        d = resolve_cost_dial(instrument=inst, on=st["as_of"],
                              notional_usd=float(dep["notional_usd"]),
                              share_price_usd=_price_of(inst, st["as_of"]))
        if not isinstance(d, CostDial):
            continue
        a = d.at_notional
        out.append({"sid": sid, "instrument": inst,
                    "d_fill": a["total_round_trip_bps"] / 2.0,
                    "flat_fill": a["flat_round_trip_bps"] / 2.0,
                    "recorded_all_in_rt": dep.get("all_in_round_trip_bps")})
    return st["as_of"], out


def leg_r(seed):
    rng = np.random.default_rng(seed)
    as_of, rows_in = real_rows()
    rows = []
    for r in rows_in:
        d, f = r["d_fill"], r["flat_fill"]
        u_model = d - f
        for sd in ABS_SD_BPS:
            for fam in ("normal", "t3"):
                r1 = _draw(rng, fam, u_model, sd, PATHS, H)
                uu, oo, _ = _states(r1, u_model)
                r3 = _draw(rng, fam, 3.0 * u_model, sd, PATHS, H)
                u3, _, _ = _states(r3, u_model)
                rows.append({**r, "flat_share": f / d, "sd_bps": sd, "family": fam,
                             "ku1_ever_over": _p(oo.any(axis=1)),
                             "ku1_ever_under": _p(uu.any(axis=1)),
                             "ku3_under_by_H": _p(u3.any(axis=1)),
                             "ku3_gate_contained_ever": _p(_contained_any(f + r3, d))})
    worst = max((max(x["ku1_ever_over"], x["ku1_ever_under"]) for x in rows), default=0.0)
    return {"as_of": as_of, "rows": rows, "worst_false": worst,
            "valid": worst <= FALSE_MAX, "n_real_rows": len(rows_in)}


# ---------------------------------------------------------------- leg G
def leg_g(seed, real):
    """(c) through the SHIPPED contain_cost, with and without the reading's
    inputs, against HEAD's formula; and the plant that lets it veto."""
    rng = np.random.default_rng(seed)
    looks = (29, 44, 59, 119, 239, 479)
    worlds = [(fam, k, s, phi) for fam in FAMILIES for k in (0.5, 1.0, 1.5, 2.0)
              for s in (0.25, 1.0) for phi in (0.0, 0.97)]
    worlds += [("t3", 1.0, 0.5, r["flat_fill"] / r["d_fill"]) for r in real]
    checked = diff = head_diff = plant_moved = 0
    for fam, k, s, phi in worlds:
        d = D_BPS
        x = _draw(rng, fam, k * d, s * d, 30, H)
        for p in range(x.shape[0]):
            for j in looks:
                fills = [float(v) for v in x[p, :j + 1]]
                with_ = ct.contain_cost(fills, round_trip_dial_bps=2 * d,
                                        flat_round_trip_bps=2 * phi * d,
                                        sample_source="paper")
                without = ct.contain_cost(fills, round_trip_dial_bps=2 * d)
                m = sum(fills) / len(fills)
                var = sum((y - m) ** 2 for y in fills) / (len(fills) - 1)
                head = (len(fills) >= FLOOR and
                        abs(m) + ct.uniform_half_width(var, len(fills)) <= (1 + MARGIN) * d)
                checked += 1
                diff += int(bool(with_.contained) != bool(without.contained))
                head_diff += int(bool(with_.contained) != bool(head))
                veto = with_.contained and with_.fidelity["all_in"]["state"] != ct.OVERSTATED
                plant_moved += int(bool(veto) != bool(with_.contained))
    return {"verdicts_checked": checked, "with_vs_without_differ": diff,
            "vs_head_formula_differ": head_diff, "no_op": diff == 0 and head_diff == 0,
            "plant_veto_moved": plant_moved, "plant_red": plant_moved > 0}


# ---------------------------------------------------------------- leg S
def leg_s(seed):
    rng = np.random.default_rng(seed)
    d = D_BPS
    over = rng.normal(0.5 * d, 0.25 * d, (200, H))
    said = sum(ct.contain_cost(list(r), round_trip_dial_bps=2 * d,
                               sample_source="venue").fidelity["all_in"]["state"]
               == ct.OVERSTATED for r in over) / 200
    bare = sum(((ct.contain(list(r), cost_dial_bps=1.5 * d).fidelity or {})
                .get("all_in") or {}).get("state") == ct.OVERSTATED for r in over) / 200
    phi = 0.97
    f, u = phi * d, (1 - phi) * d
    spread3 = f + rng.normal(3.0 * u, 2.0, (200, H))
    read_unc = sum(ct.contain_cost(list(r), round_trip_dial_bps=2 * d,
                                   flat_round_trip_bps=2 * f,
                                   sample_source="venue").fidelity["uncertain"]["state"]
                   == ct.UNDERSTATED for r in spread3) / 200
    read_allin = sum(ct.contain_cost(list(r), round_trip_dial_bps=2 * d,
                                     sample_source="venue").fidelity["all_in"]["state"]
                     == ct.UNDERSTATED for r in spread3) / 200
    gate_hides = sum(ct.contain_cost(list(r), round_trip_dial_bps=2 * d).contained
                     for r in spread3) / 200
    return {"overstated_said": said, "plant_bare_said": bare,
            "spread3_read_uncertain": read_unc, "plant_allin_level_read": read_allin,
            "spread3_gate_contained": gate_hides,
            "twin_green": said >= 0.9 and read_unc >= 0.9,
            "plant_bare_red": bare < 0.9, "plant_allin_red": read_allin < 0.9}


def run(seeds):
    out = {"seeds": list(seeds), "per_seed": {}}
    for sd in seeds:
        real = real_rows()[1]
        out["per_seed"][str(sd)] = {"V": leg_v(sd), "U": leg_u(sd + 1), "R": leg_r(sd + 2),
                                    "G": leg_g(sd + 3, real), "S": leg_s(sd + 4)}
    ps = list(out["per_seed"].values())
    # DEPARTURE (research note §4): the pre-registered fixed-width plant did
    # not go RED in leg V, so it is REPORTED with its measured rate and its
    # discriminating replacement is the domain plant, whose claim it is.
    plants = {"G veto": all(p["G"]["plant_red"] for p in ps),
              "U domain removed": all(p["U"]["plant_no_domain_red"] for p in ps),
              "S bare record": all(p["S"]["plant_bare_red"] for p in ps),
              "S all-in level": all(p["S"]["plant_allin_red"] for p in ps)}
    twins = {"G no-op": all(p["G"]["no_op"] for p in ps),
             "V valid": all(p["V"]["valid"] for p in ps),
             "U valid": all(p["U"]["valid"] for p in ps),
             "R valid": all(p["R"]["valid"] for p in ps),
             "S said": all(p["S"]["twin_green"] for p in ps),
             "shipped == vectorised": all(p["V"]["shipped_agrees"] and p["U"]["shipped_agrees"]
                                          for p in ps)}
    n_plants = len(plants)
    green = all(twins.values()) and all(plants.values())
    out["twins"], out["plants"] = twins, plants
    out["reported_not_a_plant"] = {
        "fixed_width_reasked_worst_false_V": max(p["V"]["plant_fixed_width_worst_false"] for p in ps),
        "fixed_width_reasked_worst_false_U": max(p["U"]["plant_fixed_width_worst_false"] for p in ps),
        "why": ("pre-registered as a plant; it did not go RED in leg V at the "
                "+/-50% ratio band, so it is recorded, never counted")}
    out["verdict"] = (f"{'GREEN' if green else 'RED'}: {sum(twins.values())} of "
                      f"{len(twins)} twins GREEN, {n_plants} plants ran, "
                      f"{sum(plants.values())} of {n_plants} RED, over {len(seeds)} seeds")
    # every number in the record is a JSON number: a numpy scalar that fell
    # through to default=str once wrote a count as the string "0"
    _bad = []

    def _walk(o, path="per_seed"):
        if isinstance(o, dict):
            for k, v in o.items():
                _walk(v, f"{path}.{k}")
        elif isinstance(o, list):
            for i, v in enumerate(o):
                _walk(v, f"{path}[{i}]")
        elif isinstance(o, np.generic):
            _bad.append(path)
    _walk(out["per_seed"])
    if _bad:
        raise SystemExit(f"numpy scalars would serialise as strings: {_bad[:5]}")
    blob = json.dumps(out["per_seed"], sort_keys=True, default=str).encode()
    out["digest"] = hashlib.sha256(blob).hexdigest()[:16]
    return out, green


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", default=None, help="the run day, YYYY-MM-DD (fresh seed)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    seeds = list(R24["seeds"]["fixed"])
    if a.fresh:
        fresh = int(a.fresh.replace("-", ""))
        if fresh in seeds:
            raise SystemExit(f"the fresh seed {fresh} equals a fixed seed: it would "
                             "replace that seed's run, not add one")
        seeds.append(fresh)
    out, green = run(seeds)
    print(out["verdict"], "digest", out["digest"])
    for k, v in {**out["twins"], **out["plants"]}.items():
        print(f"  {k}: {v}")
    text = json.dumps(out, indent=1, sort_keys=True, default=str)
    # F66 second fold (CL-235, with prod-7a's agreement): an explicit --out goes
    # through write_record too, so one under artifacts/ can never replace a
    # record; resolved from the cwd first, as Path(a.out) was, and written
    # plainly anywhere outside the artifacts folder, exactly as before.
    from adaptive_apex.governance.gate_report import write_record
    write_record(text, Path(a.out).resolve() if a.out else ARTIFACT)
    return 0 if green else 1


if __name__ == "__main__":
    raise SystemExit(main())
