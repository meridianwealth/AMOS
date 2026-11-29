"""MC V-gate for the per-cell prediction (build order line 8, item 5).
Seed 20260916.

QUESTION. Does the SHIPPED predictor (`research/cell_prediction.Predictor`,
hierarchical base rates shrunk toward the pool) carry calibration SKILL
over the pool-constant baseline on cells it has never seen — and is it
beaten by anything simpler, or by a windowed fit that tracks the
non-stationary cell mix?

DATA. The loop's own record, read chronologically (append order IS time
on bg_progress; judged rows by run_on, stable). The FIT set is the first
(1 - HOLDOUT) of rows; the HOLDOUT is the rest — the most recent cells,
which since line 6 are the daily equity/forex focus rather than the
intraday-crypto mass the fit set is dominated by. That is the honest
test, not a defect of the split.

RULES COMPARED, per head:
  pool         the baseline every record row carries (Dirichlet(1) pool).
  family       family rate shrunk toward pool.
  key          key rate (effect|family, class, interval), add-one, unshrunk.
  hier         SHIPPED: key -> family -> pool, K = 8 (attention_index).
  hier_recent  hier fitted on the last WINDOW rows of the fit set only.

SCORES. Multiclass Brier and log score on the holdout; skill = 1 -
Brier_rule / Brier_pool. Bootstrap over holdout rows, N_BOOT resamples,
common seed, for the 2.5% quantile of skill.

PLANTS (the harness refuting itself):
  leak     the rule fitted on fit + HOLDOUT, scored on the same holdout —
           what "written after the result was known" buys; the gap
           between leak skill and honest skill is printed, and the
           harness is RED if leak skill is NOT above honest skill for the
           stage head (a harness that cannot see leakage cannot guard it).
  shuffle  holdout actuals permuted (seeded): no skill may be manufactured
           from noise — skill's 97.5% quantile must be <= 0, else the
           scorer is broken -> RED.
           HARNESS DEFECT 1, FOUND BY THE FIRST RUN (2026-09-18), kept as
           a note: this plant was first written "the interval must COVER
           zero". Wrong null. A permutation preserves the pool marginal,
           so the pool baseline is unmoved while a SHARP predictor is
           confidently wrong on shuffled labels — its skill is strongly
           NEGATIVE (stage -0.44, kc4 -0.07 on the first run), which is
           the signature of a skilled predictor, not a broken scorer. The
           criterion was corrected to one-sided; the predictor was not
           changed (R3: the check is corrected on its own evidence, the
           build is not shaped to the check).

THE GATE, PRE-REGISTERED (written before the first run):
  GREEN iff, on the STAGE head and the KC4 head,
    (a) shipped skill's 2.5% bootstrap quantile > 0, AND
    (b) no rule beats shipped by more than TOL relative Brier (else the
        gate names the winner and is RED: ship that instead), AND
    (c) both plants behave.
  The G1 head is REPORTED, not gated: 17 positives in 2,952 judged rows
  (measured 2026-09-18) make its skill indistinguishable from zero by
  construction; gating on it would be gating on nothing.
Exit 1 on RED.
"""
from __future__ import annotations

import json
import os
import random
import sys
from typing import Dict, List, Mapping, Sequence, Tuple

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.research import cell_prediction as cp   # noqa: E402

#: R-24 (addendum 549): the two directions this gate tests, read from its
#: recorded run of 2026-10-03 (its plants are internal), not invented.
R24 = {
    "red": [
        "internal plant `leak` (the rule fitted on fit + HOLDOUT, scored on the holdout) must buy skill it has no right to — measured +0.0494 on kc4, 2026-10-03",
        "internal plant `shuffle` (labels shuffled) must read NO skill — measured -0.1121 [-0.1533, -0.0707], 2026-10-03"
    ],
    "green": [
        "the SHIPPED hier rule's bootstrap 2.5% quantile of skill above 0 on the holdout: MC CELL-PREDICTION GREEN on the fixed seed, 2026-10-03"
    ],
    "same_path": "the same fit/holdout split and the same scoring; the shipped rule vs the leaked and shuffled rules",
    "seeds": {
        "fixed": [
            20260916
        ],
        "fresh": "takes no --seed: fixed only (stated); SEED is a module constant"
    },
    "derived_by": "read from the gate's recorded output of 2026-10-03 (artifacts/r24_gate_runs.json), hand-declared because its plants are internal and print no 'RED (plant seen)' line"
}

SEED = 20260916
N_BOOT = 300
HOLDOUT = 0.20          # chronological share held out, a priori
WINDOW = 20_000         # rows, the recent-window arm, a priori
TOL = 0.05              # relative Brier tolerance for "beaten", a priori
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RULES = ("pool", "family", "key", "hier", "hier_recent")


def _jsonl(path: str) -> List[dict]:
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
    return out


def load(repo: str) -> Tuple[List[dict], List[dict]]:
    st = os.path.join(repo, "data", "loop_state")
    prog = [r for r in _jsonl(os.path.join(st, "bg_progress.jsonl"))
            if cp.parse_cell_key(str(r.get("cell", ""))) is not None
            and cp.stage_of_outcome(r.get("outcome")) is not None]
    judged = _jsonl(os.path.join(st, "bg_failures.jsonl")) + \
        _jsonl(os.path.join(st, "bg_passes.jsonl"))
    judged = [r for r in judged if cp.judged_actuals(r)[0] is not None]
    judged.sort(key=lambda r: str(r.get("run_on", "")))   # stable
    return prog, judged


def split(rows: Sequence[dict], holdout: float) -> Tuple[List[dict], List[dict]]:
    n = int(len(rows) * (1.0 - holdout))
    return list(rows[:n]), list(rows[n:])


def fit(prog_fit: Sequence[dict], judged_fit: Sequence[dict], rule: str) -> cp.Predictor:
    if rule == "hier_recent":
        return cp.Predictor.fit(prog_fit[-WINDOW:], judged_fit[-max(1, int(len(judged_fit) * WINDOW / max(len(prog_fit), 1))):])
    return cp.Predictor.fit(prog_fit, judged_fit)


def level_of(rule: str) -> str:
    return {"pool": "pool", "family": "family", "key": "key",
            "hier": "hier", "hier_recent": "hier"}[rule]


def score_stage(pred: cp.Predictor, rule: str, hold: Sequence[dict]) -> List[Tuple[float, float, float]]:
    """(brier, pool_brier, log) per holdout cell."""
    out = []
    for r in hold:
        sym, eff, iv, _ = cp.parse_cell_key(str(r["cell"]))
        actual = cp.stage_of_outcome(r["outcome"])
        p, _, _ = pred.stage.probs((eff, cp.class_of(sym), iv), level=level_of(rule))
        pool = pred.stage.pool_probs()
        out.append((cp.brier(p, actual, cp.STAGES), cp.brier(pool, actual, cp.STAGES),
                    cp.log_score(p, actual)))
    return out


def score_judged(pred: cp.Predictor, rule: str, hold: Sequence[dict], head: str
                 ) -> List[Tuple[float, float, float]]:
    out = []
    h = pred.g1 if head == "g1" else pred.kc4
    for r in hold:
        g1, band, _ = cp.judged_actuals(r)
        actual = g1 if head == "g1" else band
        if actual is None:
            continue
        key = (str(r.get("family") or ""), cp.class_of(str(r.get("instrument") or "")),
               str(r.get("interval") or "1d"))
        p, _, _ = h.probs(key, level=level_of(rule))
        pool = h.pool_probs()
        out.append((cp.brier(p, actual, h.classes), cp.brier(pool, actual, h.classes),
                    cp.log_score(p, actual)))
    return out


def summarise(scores: Sequence[Tuple[float, float, float]], rng: random.Random
              ) -> Dict[str, float]:
    n = len(scores)
    if n == 0:
        return {"n": 0}
    mb = sum(s[0] for s in scores) / n
    pb = sum(s[1] for s in scores) / n
    ml = sum(s[2] for s in scores) / n
    sk = 1.0 - mb / pb if pb > 0 else 0.0
    boots = []
    for _ in range(N_BOOT):
        idx = [rng.randrange(n) for _ in range(n)]
        b = sum(scores[i][0] for i in idx) / n
        p = sum(scores[i][1] for i in idx) / n
        boots.append(1.0 - b / p if p > 0 else 0.0)
    boots.sort()
    return {"n": n, "brier": mb, "pool_brier": pb, "log": ml, "skill": sk,
            "skill_q025": boots[int(0.025 * (N_BOOT - 1))],
            "skill_q975": boots[int(0.975 * (N_BOOT - 1))]}


def shuffled(scores_fn, pred, rule, hold, head, rng: random.Random):
    """Permute the actuals across the holdout, keep the predictions."""
    rows = list(hold)
    if head == "stage":
        outs = [r["outcome"] for r in rows]
        rng.shuffle(outs)
        rows = [dict(r, outcome=o) for r, o in zip(rows, outs)]
        return scores_fn(pred, rule, rows)
    keys = ("g1_state", "kc4_spa_p")
    vals = [(r.get("g1_state"), r.get("kc4_spa_p")) for r in rows]
    rng.shuffle(vals)
    rows = [dict(r, g1_state=v[0], kc4_spa_p=v[1]) for r, v in zip(rows, vals)]
    return scores_fn(pred, rule, rows, head)


def main() -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    rng = random.Random(SEED)
    prog, judged = load(REPO)
    prog_fit, prog_hold = split(prog, HOLDOUT)
    jud_fit, jud_hold = split(judged, HOLDOUT)
    print(f"MC CELL-PREDICTION seed {SEED} N_BOOT={N_BOOT} holdout={HOLDOUT} "
          f"window={WINDOW} tol={TOL}")
    print(f"  stage rows: fit {len(prog_fit)} / holdout {len(prog_hold)}; "
          f"judged rows: fit {len(jud_fit)} / holdout {len(jud_hold)}")
    if not prog_hold or not jud_hold:
        print("MC CELL-PREDICTION RED — empty holdout: nothing to score")
        return 1

    results: Dict[str, Dict[str, dict]] = {}
    preds = {rule: fit(prog_fit, jud_fit, rule) for rule in RULES}
    for head in ("stage", "g1", "kc4"):
        results[head] = {}
        for rule in RULES:
            pred = preds[rule]
            sc = (score_stage(pred, rule, prog_hold) if head == "stage"
                  else score_judged(pred, rule, jud_hold, head))
            results[head][rule] = summarise(sc, random.Random(SEED))
        # plants on the shipped rule
        leak_pred = cp.Predictor.fit(prog_fit + prog_hold, jud_fit + jud_hold)
        sc_leak = (score_stage(leak_pred, "hier", prog_hold) if head == "stage"
                   else score_judged(leak_pred, "hier", jud_hold, head))
        results[head]["PLANT_leak"] = summarise(sc_leak, random.Random(SEED))
        sc_null = (shuffled(score_stage, preds["hier"], "hier", prog_hold, head, random.Random(SEED + 1))
                   if head == "stage" else
                   shuffled(score_judged, preds["hier"], "hier", jud_hold, head, random.Random(SEED + 1)))
        results[head]["PLANT_shuffle"] = summarise(sc_null, random.Random(SEED))

    red: List[str] = []
    for head in ("stage", "g1", "kc4"):
        print(f"\n  HEAD {head}")
        for rule, s in results[head].items():
            if s.get("n", 0) == 0:
                print(f"    {rule:14s} n=0")
                continue
            print(f"    {rule:14s} n={s['n']:6d} brier={s['brier']:.4f} "
                  f"(pool {s['pool_brier']:.4f}) log={s['log']:.4f} "
                  f"skill={s['skill']:+.4f} [{s['skill_q025']:+.4f}, {s['skill_q975']:+.4f}]")
        ship = results[head]["hier"]
        gated = head in ("stage", "kc4")
        if ship.get("n", 0) == 0:
            if gated:
                red.append(f"{head}: shipped rule scored nothing")
            continue
        # (a) skill above zero at the lower bound
        if gated and not ship["skill_q025"] > 0:
            red.append(f"{head}: shipped skill lower bound {ship['skill_q025']:+.4f} <= 0")
        # (b) beaten by another rule beyond tolerance
        for rule in RULES:
            if rule == "hier":
                continue
            s = results[head][rule]
            if s.get("n", 0) and s["brier"] < ship["brier"] * (1.0 - TOL):
                msg = (f"{head}: rule {rule} beats shipped by "
                       f"{1 - s['brier'] / ship['brier']:.1%} relative Brier — ship {rule}")
                if gated:
                    red.append(msg)
                else:
                    print(f"    note: {msg} (reported, not gated)")
        # (c) plants
        leak = results[head]["PLANT_leak"]
        if gated and not leak["skill"] > ship["skill"]:
            red.append(f"{head}: leak plant skill {leak['skill']:+.4f} not above honest "
                       f"{ship['skill']:+.4f} — the harness cannot see leakage")
        null = results[head]["PLANT_shuffle"]
        if gated and null["skill_q975"] > 0.0:
            red.append(f"{head}: shuffle plant skill upper bound {null['skill_q975']:+.4f} "
                       f"> 0 — skill manufactured from noise; the scorer is broken")
        print(f"    leakage bought {leak['skill'] - ship['skill']:+.4f} skill on {head}; "
              f"shuffle null skill {null['skill']:+.4f}")

    out = os.path.join(REPO, "data", "loop_state", "mc_cell_prediction.json")
    try:
        with open(out, "w", encoding="utf-8") as fh:
            json.dump({"seed": SEED, "n_boot": N_BOOT, "holdout": HOLDOUT,
                       "window": WINDOW, "tol": TOL, "results": results,
                       "red": red}, fh, indent=1, sort_keys=True)
    except OSError:
        pass
    if red:
        print("\nMC CELL-PREDICTION RED")
        for r in red:
            print("  -", r)
        return 1
    print("\nMC CELL-PREDICTION GREEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
