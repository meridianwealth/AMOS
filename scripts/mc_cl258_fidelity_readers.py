"""CL-258 gate — T2's cost-fidelity reading gets readers, and only a VENUE
reading that proves the registry wrong may page.

Pre-registered in `research/R-CL258-fidelity-readers.md` §0 before this ran.
Every world is a planted T2 status map whose fidelity blocks come from the
SHIPPED `containment.fidelity_block`; the readers under test are the shipped
`containment.fidelity_digest` / `fidelity_outcome` and `alerts.rules.
cost_fidelity` (its status read redirected to the planted map in memory —
nothing here writes a file except the record, through `write_record`).

Legs (§0):
  I1  paper carries no venue information: paper-only worlds read the same
      digest whatever the venue's true cost, so paging paper detects nothing
  I2  a decisive venue reading pages: exactly one P1 per (strategy, level)
      and an AMBER receipt
  I3  quiet twins: non-decisive venue readings and EVERY paper reading raise
      no P1 and no AMBER
  I4  no silence: rows without a reading are counted; no reading at all is
      SKIPPED, never GREEN
  I5  the other alarms do not move: rules.evaluate's other candidates are
      identical with and without the new rule
Plants (each the shipped reader with one thing made wrong) must go RED.

DETERMINISM: fixed seeds below plus the run day as the fresh seed; no clock
is read. A fresh seed equal to a fixed seed is refused.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.testing import containment as ct  # noqa: E402
from adaptive_apex.alerts import rules  # noqa: E402

R24 = {
    "red": [
        "P1 a reader that pages a decisive PAPER reading",
        "P2 a reader that reads the all-in level only and misses an uncertain-level venue error",
        "P3 a digest that drops rows without a reading silently",
        "P4 an alert keyed on the state alone, collapsing two strategies into one P1",
    ],
    "green": [
        "the shipped cost_fidelity: one P1 per decisive venue (strategy, level), none from paper",
        "the shipped fidelity_outcome: AMBER only on a decisive venue reading, SKIPPED on none",
        "the shipped fidelity_digest: every row without a reading counted with its reason",
        "the shipped key fidelity:<sid>:<level>:<state>: one candidate per strategy and level",
    ],
    "same_path": ("each plant is the shipped reader with one thing made wrong, run on the "
                  "same planted worlds and the same oracle as its twin"),
    # fixed seeds are spelled as non-dates: a run-day fresh seed once equalled
    # a date-spelled fixed seed and replaced it silently (CL-225's gate)
    "seeds": {"fixed": [2581017, 2581018], "fresh": "the run day"},
}

ARTIFACT_DIR = REPO / "artifacts" / "cl258_fidelity_readers_2026-10-15"
ARTIFACT = ARTIFACT_DIR / "mc_cl258_fidelity_readers.json"
WORLDS = 400
SIDS = ("S-A", "S-B", "S-C", "S-D", "S-E", "S-F")


# ---------------------------------------------------------------- worlds ---

def _fills(rng: random.Random, mean: float, sd: float, n: int, skew: bool) -> list:
    if skew:   # a right-skewed cost, the shape CL-225's domain exists for
        return [mean * rng.lognormvariate(0.0, 0.5) / 1.1331 + rng.gauss(0, sd) for _ in range(n)]
    return [mean + rng.gauss(0.0, sd) for _ in range(n)]


def _world(rng: random.Random, *, venue_truth: float = None, paper_only: bool = False) -> dict:
    """One planted status map. Paper fills are drawn from the TWIN's model
    (the class rate plus the restatement), which never reads the venue; venue
    fills from the venue's true cost = registry x truth."""
    status = {}
    for sid in SIDS:
        kind = rng.random()
        if kind < 0.15:                                  # a row with no reading
            status[sid] = {"state": "REFUSED", "why": "cost dial ABSENT (planted)"}
            continue
        d_fill = rng.uniform(4.0, 40.0)                  # the registry's per-fill all-in
        flat = d_fill * rng.choice((0.0, 0.3, 0.9))      # the contractual flat per fill
        twin = d_fill * rng.choice((0.4, 1.0, 1.6))      # the twin's class rate vs registry
        row = {"state": "HOLDING_AT_T1", "why": "planted",
               "pool": {"own": {}}, "cost": {}}
        n_p = rng.choice((0, 12, 40, 120))
        sd = rng.choice((0.5, 2.0))
        row["pool"]["own"]["fidelity"] = ct.fidelity_block(
            _fills(rng, twin, sd, n_p, False), d_fill=d_fill, flat_per_fill_bps=flat,
            sample_source="paper")
        if paper_only or rng.random() < 0.3:
            row["cost"]["fidelity_venue"] = ct.venue_fidelity_absent("no venue fill (planted)")
        else:
            truth = venue_truth if venue_truth is not None else rng.choice((0.5, 1.0, 3.0))
            n_v = rng.choice((10, 40, 120, 300))
            # a venue error only in the UNCERTAIN part half the time: the flat
            # is contractual and right, the spread is wrong
            if rng.random() < 0.5:
                v_mean = flat + (d_fill - flat) * truth
            else:
                v_mean = d_fill * truth
            row["cost"]["fidelity_venue"] = ct.fidelity_block(
                _fills(rng, v_mean, sd, n_v, rng.random() < 0.3), d_fill=d_fill,
                flat_per_fill_bps=flat, sample_source="venue")
        status[sid] = row
    return status


def _oracle(status: dict) -> dict:
    """What the record holds, read straight off the blocks — not by any reader."""
    venue, paper, without = set(), set(), 0
    for sid, row in status.items():
        blks = []
        f = ((row.get("pool") or {}).get("own") or {}).get("fidelity")
        if f:
            blks.append(f)
        v = (row.get("cost") or {}).get("fidelity_venue")
        if v:
            blks.append(v)
        if not blks:
            without += 1
        for b in blks:
            for level in ("all_in", "uncertain"):
                st = b[level]["state"]
                if st in ct.DECISIVE_STATES:
                    (venue if b["sample_source"] == "venue" else paper).add((sid, level, st))
    return {"venue": venue, "paper": paper, "without": without,
            "any_reading": any(((r.get("pool") or {}).get("own") or {}).get("fidelity")
                               or (r.get("cost") or {}).get("fidelity_venue")
                               for r in status.values())}


# --------------------------------------------------------------- readers ---

def _alert(status: dict) -> list:
    """The shipped rule, its status read redirected to the planted map."""
    real = rules._read_json
    try:
        rules._read_json = lambda p: {"as_of": "planted", "status": status}
        cands, diags = rules.cost_fidelity("planted-root")
    finally:
        rules._read_json = real
    assert not diags, diags
    return cands


def _plant_pages_paper(status):
    dig = ct.fidelity_digest(status)
    return [f"fidelity:{s}:{l}:{st}" for src in ("venue", "paper")
            for s, l, st in dig["decisive"][src]]


def _plant_all_in_only(status):
    dig = ct.fidelity_digest(status)
    return [f"fidelity:{s}:{l}:{st}" for s, l, st in dig["decisive"]["venue"] if l == "all_in"]


def _plant_drops_without(status):
    d = ct.fidelity_digest(status)
    d = dict(d, without=[])
    return d


def _plant_key_on_state(status):
    dig = ct.fidelity_digest(status)
    keys = []
    for s, l, st in dig["decisive"]["venue"]:
        k = f"fidelity:{st}"
        if k not in keys:
            keys.append(k)
    return keys


# ------------------------------------------------------------------- legs ---

def run_seed(seed: int) -> dict:
    rng = random.Random(seed)
    res = {"worlds": WORLDS, "I2_fail": 0, "I3_fail": 0, "I4_fail": 0,
           "venue_decisive_worlds": 0, "paper_decisive_worlds": 0, "skipped_worlds": 0,
           "plants": {"P1": 0, "P2": 0, "P3": 0, "P4": 0},
           "plant_opportunities": {"P1": 0, "P2": 0, "P3": 0, "P4": 0}}
    for _ in range(WORLDS):
        st = _world(rng)
        orc = _oracle(st)
        cands = _alert(st)
        keys = {c.key for c in cands}
        want = {f"fidelity:{s}:{l}:{x}" for s, l, x in orc["venue"]}
        dig = ct.fidelity_digest(st)
        out = ct.fidelity_outcome(dig)
        res["venue_decisive_worlds"] += bool(orc["venue"])
        res["paper_decisive_worlds"] += bool(orc["paper"])
        # I2 + I3: exactly the venue decisive set; AMBER iff it is non-empty
        if keys != want or len(cands) != len(want) or any(c.tier != rules.P1 for c in cands):
            res["I2_fail"] += 1
        exp_out = ("SKIPPED" if not orc["any_reading"] else
                   "AMBER" if orc["venue"] else "GREEN")
        if out != exp_out:
            res["I3_fail"] += 1
        res["skipped_worlds"] += out == "SKIPPED"
        # I4: rows without a reading counted
        if len(dig["without"]) != orc["without"]:
            res["I4_fail"] += 1
        # plants: RED when they disagree with the oracle on a world where they could
        # DEPARTURE 1 (found by running it, research note section 4): a world is an
        # opportunity for P1 only where a decisive PAPER key is not also a venue
        # key - otherwise the plant's set equals the right one and it is unseeable
        if orc["paper"] - orc["venue"]:
            res["plant_opportunities"]["P1"] += 1
            res["plants"]["P1"] += set(_plant_pages_paper(st)) != want
        if any(l == "uncertain" for _, l, _ in orc["venue"]):
            res["plant_opportunities"]["P2"] += 1
            res["plants"]["P2"] += set(_plant_all_in_only(st)) != want
        if orc["without"]:
            res["plant_opportunities"]["P3"] += 1
            res["plants"]["P3"] += len(_plant_drops_without(st)["without"]) != orc["without"]
        # DEPARTURE 2: P4 can only show where two venue keys share a state; two
        # strategies in DIFFERENT states collapse nothing under a state-only key
        if len({x for _, _, x in orc["venue"]}) < len(orc["venue"]):
            res["plant_opportunities"]["P4"] += 1
            res["plants"]["P4"] += len(_plant_key_on_state(st)) != len(want)
    # I4b: an empty record is SKIPPED, never GREEN
    empty = {sid: {"state": "REFUSED", "why": "planted"} for sid in SIDS}
    res["I4_empty_outcome"] = ct.fidelity_outcome(ct.fidelity_digest(empty))
    # I1: paper-only worlds, the same seed, three venue truths — identical digests
    lines = []
    for truth in (0.5, 1.0, 3.0):
        r2 = random.Random(seed * 7 + 1)
        worlds = [_world(r2, venue_truth=truth, paper_only=True) for _ in range(100)]
        lines.append([(ct.fidelity_digest(w)["line"],
                       ct.fidelity_outcome(ct.fidelity_digest(w)), len(_alert(w)))
                      for w in worlds])
    res["I1_identical_across_truths"] = lines[0] == lines[1] == lines[2]
    res["I1_any_page"] = sum(x[2] for x in lines[2])
    return res


def leg_i5() -> dict:
    """The other alarms do not move: rules.evaluate on the real root, with
    the new rule and with it emptied; every non-fidelity candidate identical."""
    real = rules.cost_fidelity
    a, _ = rules.evaluate(str(REPO), now=0.0, day="2026-10-15")
    try:
        rules.cost_fidelity = lambda root: ([], [])
        b, _ = rules.evaluate(str(REPO), now=0.0, day="2026-10-15")
    finally:
        rules.cost_fidelity = real
    ka = sorted(c.key for c in a if not c.key.startswith("fidelity:"))
    kb = sorted(c.key for c in b)
    return {"identical": ka == kb, "n_other": len(ka),
            "fidelity_candidates_live": sum(c.key.startswith("fidelity:") for c in a)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fresh", default=None, help="the run day, YYYY-MM-DD (fresh seed)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    seeds = list(R24["seeds"]["fixed"])
    if a.fresh:
        fresh = int(a.fresh.replace("-", ""))
        if fresh in seeds:
            raise SystemExit(f"the fresh seed {fresh} equals a fixed seed: refused")
        seeds.append(fresh)
    per_seed = {str(s): run_seed(s) for s in seeds}
    i5 = leg_i5()
    twins = []
    for s, r in per_seed.items():
        twins += [("I2/I3 alert exact", r["I2_fail"] == 0),
                  ("I3 outcome", r["I3_fail"] == 0),
                  ("I4 counted", r["I4_fail"] == 0),
                  ("I4 empty SKIPPED", r["I4_empty_outcome"] == "SKIPPED"),
                  ("I1 identical", r["I1_identical_across_truths"] and r["I1_any_page"] == 0),
                  ("worlds exercise venue AND paper decisive",
                   r["venue_decisive_worlds"] > 0 and r["paper_decisive_worlds"] > 0)]
    twins.append(("I5 other alarms unmoved", i5["identical"]))
    plants = {}
    for p in ("P1", "P2", "P3", "P4"):
        opp = sum(r["plant_opportunities"][p] for r in per_seed.values())
        hit = sum(r["plants"][p] for r in per_seed.values())
        plants[p] = {"opportunities": opp, "red_worlds": hit, "RED": opp > 0 and hit == opp}
    green = all(ok for _, ok in twins) and all(v["RED"] for v in plants.values())
    rec = {"gate": "CL-258 fidelity readers", "verdict": "GREEN" if green else "RED",
           "seeds": seeds, "per_seed": per_seed, "I5": i5,
           "twins": [{"leg": n, "ok": ok} for n, ok in twins], "plants": plants,
           "prereg": "research/R-CL258-fidelity-readers.md section 0"}
    body = json.dumps({k: v for k, v in rec.items() if k != "digest"}, sort_keys=True)
    rec["digest"] = hashlib.sha256(body.encode()).hexdigest()[:16]
    text = json.dumps(rec, indent=1, sort_keys=True) + "\n"
    print(f"{rec['verdict']}: twins {sum(ok for _, ok in twins)}/{len(twins)}, "
          f"plants RED {sum(v['RED'] for v in plants.values())}/4, digest {rec['digest']}")
    for n, ok in twins:
        if not ok:
            print("  TWIN FAILED:", n)
    for p, v in plants.items():
        print(f"  {p}: {v['red_worlds']}/{v['opportunities']} worlds RED")
    from adaptive_apex.governance.gate_report import write_record
    write_record(text, Path(a.out).resolve() if a.out else ARTIFACT)
    return 0 if green else 1


if __name__ == "__main__":
    sys.exit(main())
