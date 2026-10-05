"""MC gate — closing the gap between what the AUDIT can check and what the
JUDGEMENT gets wrong (research/R-JUDGE-audit.md, 2026-10-05).

THE PROBLEM. R-DRILL left a residual: with every artefact present, a wrong
GAP is still built whenever the agent's judgement is wrong, because presence
is checkable and quality is not. This session's record (measured): six wrong
judgements; four were caught by a KNOWN ANSWER or a FALSIFIED CLAIM (a twin
the detector disagreed with, a docstring, a validation run, arithmetic); two
were MISREADINGS OF THE RECORD (premature closure — Graber 2005) caught only by
the owner's question.

TWO KINDS OF WRONG JUDGEMENT, modelled separately:
  R (reading)    the record was misread — the gap is named against facts that
                 are not so. Base rate r_R.
  M (mechanism)  the record was read right and the wrong mechanism was built.
                 Base rate r_M.
The agent DRIFTS: at mid-run its error rates multiply by `drift` (a model
update, a new track, fatigue of context — unmeasured, a priori).

MECHANISMS (each an audit that reads something other than the artefact's
presence; effect sizes graded in the note):
  DIFF        differential + pre-mortem written before the gap is named: >= 2
              alternative gaps with the evidence that separates them, and
              "assume this fix failed — why?" (prospective hindsight raises
              reasons found by ~30%, Mitchell, Russo & Pennington 1989, A;
              premature closure is the commonest diagnostic error, Graber et
              al. 2005, A). Cuts both base rates by 25% (E — the transfer from
              reasons-found to errors-made is pre-registered here, not known).
  PREDICT     a FALSIFIABLE FIX CONTRACT recorded before the fix: which
              receipts go quiet, which must NOT move, the plant's flip, by
              when. The checker scores it at closure (forecasting accountability,
              Tetlock/Mellers 2014, A; preregistration, Nosek 2018, A). Catches
              an M error with 0.8, an R error with 0.3 (a misread record often
              still predicts the right detector).
  BLIND       an INDEPENDENT re-derivation of the gap from the evidence pack by
              a reader with an assigned PERSPECTIVE (perspective-based reading,
              Basili et al. 1996, A) and without the first answer. Errors are
              CORRELATED (Knight & Leveson 1986, A): it catches an R error with
              1 - 0.3 and an M error with 1 - 0.5; costs 0.3 agent-days; a false
              disagreement (0.08) sends a sound row to the sitting.
  SELF        the same agent re-reviews its own judgement — the contrary arm:
              LLMs largely fail to self-correct reasoning without external
              feedback (Huang et al., ICLR 2024, A). Catches either with 0.1.
  CANARY      known-answer rows (sealed plants FOR THE AGENT) at a share `c` of
              the queue; their accuracy estimates the agent's (capture-recapture
              logic, Eick et al. 1992, A) and, when it falls below a bound,
              routes EVERY row to BLIND until it recovers. Cost: c of capacity.

POLICIES: PRESENCE (today) · SELF · PREDICT · BLIND_ALL · COMBINED (DIFF +
PREDICT on every row + BLIND on the top-exposure quarter + CANARY-adaptive).

MEASURED per policy over `--rows`: wrong gaps caught BY THE AUDIT, wrong gaps
that STOOD (shipped, uncaught), owner load (sitting items), agent cost, and
how many rows after the drift until it was noticed.

PLANTS (R-24 (a)): --plant-perfect-agent (no errors) must leave every policy
with zero wrong gaps -> RED; --plant-blind-correlated (rho = 1) must make
BLIND catch nothing -> RED. Seeded; no clock; exit 1 on a plant seen.
"""
from __future__ import annotations

import argparse
import json
import os
import random

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

#: R-24 (addendum 549)
R24 = {
    "red": ["--plant-perfect-agent: no judgement errors -> zero wrong gaps under every policy -> RED (plant seen)",
            "--plant-blind-correlated: a second reader who shares every error catches nothing -> RED (plant seen)"],
    "green": ["the unplanted run: caught-at-audit, stood, owner load, agent cost, drift latency per policy; exit 0"],
    "same_path": "the same rows, errors and drift under every policy",
    "seeds": {"fixed": [20261005], "fresh": "--seed <run day> on demand"},
}

OUT = os.path.join("artifacts", "mc_judgement_audit.json")
R_R, R_M = 0.10, 0.10          # base rates; this session: 6 wrong of ~30 judgements, split 2 R / 4 M (derived, small N)
DRIFT = 2.0                    # a priori
P_PRED = {"M": 0.8, "R": 0.3}
RHO_BLIND = {"R": 0.3, "M": 0.5}
P_SELF = 0.1
DIFF_CUT = 0.25
CANARY_SHARE, CANARY_WINDOW, CANARY_BOUND = 0.10, 30, 0.85
BLIND_COST, BLIND_FALSE = 0.3, 0.08
CANARY_COST = 1.0


def run(policy, rows, seed, perfect=False, rho_one=False):
    rng = random.Random(f"{seed}:{policy}")
    caught = stood = sitting = 0
    cost = 0.0
    canary_hist = []
    adaptive_blind = False
    v2 = policy in ("COMBINED_V2", "COMBINED_V3", "COMBINED_V4")
    v3 = policy == "COMBINED_V3"
    cusum, p0, on_until = 0.0, None, -1
    v4 = policy == "COMBINED_V4"
    obs = []                      # V4: per real row, was an error OBSERVED (blind disagreement or broken contract)
    base4 = None
    bound = CANARY_BOUND
    calibrated = not v2
    drift_at = rows // 2
    drift_seen_at = None
    for i in range(rows):
        mult = DRIFT if i >= drift_at else 1.0
        rR, rM = (0.0, 0.0) if perfect else (R_R * mult, R_M * mult)
        diff = policy in ("COMBINED", "COMBINED_V2", "COMBINED_V3", "COMBINED_V4")
        if diff:
            rR, rM = rR * (1 - DIFF_CUT), rM * (1 - DIFF_CUT)
        # canaries: a share of the queue has a known answer
        if policy in ("COMBINED", "COMBINED_V2", "COMBINED_V3") and rng.random() < CANARY_SHARE:
            cost += CANARY_COST
            ok = rng.random() >= (rR + rM)
            canary_hist.append(ok)
            if v3:
                # Bernoulli CUSUM on canary ERRORS (Page 1954): reference k
                # midway between the baseline error p0 and its doubling, h = 4
                # (a priori); p0 derived from the first 2 windows of canaries
                if p0 is None and len(canary_hist) >= 2 * CANARY_WINDOW:
                    p0 = 1 - sum(canary_hist) / len(canary_hist)
                if p0 is not None:
                    k = 1.5 * p0
                    cusum = max(0.0, cusum + (0.0 if ok else 1.0) - k)
                    if cusum > 4.0:
                        if not adaptive_blind and i >= drift_at and drift_seen_at is None:
                            drift_seen_at = i - drift_at
                        adaptive_blind, on_until, cusum = True, i + 400, 0.0
                if adaptive_blind and i > on_until:
                    adaptive_blind = False
                continue
            if not calibrated and len(canary_hist) >= 2 * CANARY_WINDOW:
                # V2: the bound is DERIVED from the canaries' own baseline —
                # baseline accuracy minus two standard errors of a window
                p0 = sum(canary_hist) / len(canary_hist)
                bound = p0 - 2 * (p0 * (1 - p0) / CANARY_WINDOW) ** 0.5
                calibrated = True
            recent = canary_hist[-CANARY_WINDOW:]
            if calibrated and len(recent) >= 10:
                acc = sum(recent) / len(recent)
                if acc < bound and not adaptive_blind:
                    adaptive_blind = True
                    if i >= drift_at and drift_seen_at is None:
                        drift_seen_at = i - drift_at
                elif acc >= bound + 0.05:
                    adaptive_blind = False
            continue
        cost += 1.0
        u = rng.random()
        kind = "R" if u < rR else ("M" if u < rR + rM else None)
        blind_here = policy == "BLIND_ALL" or (policy in ("COMBINED", "COMBINED_V2", "COMBINED_V3", "COMBINED_V4") and (rng.random() < 0.25 or adaptive_blind))
        detected = False
        if kind:
            if policy == "SELF" and rng.random() < P_SELF:
                detected = True
            if policy in ("PREDICT", "COMBINED", "COMBINED_V2", "COMBINED_V3", "COMBINED_V4") and rng.random() < P_PRED[kind]:
                detected = True
            if blind_here:
                rho = 1.0 if rho_one else RHO_BLIND[kind]
                if rng.random() >= rho:
                    detected = True
        false_dis = False
        if blind_here:
            cost += BLIND_COST
            if not kind and rng.random() < BLIND_FALSE:
                false_dis = True
                if v2:
                    # a THIRD independent reader breaks the tie; only a
                    # disagreement that survives it reaches the owner
                    cost += BLIND_COST
                    if rng.random() < BLIND_FALSE:
                        sitting += 1
                else:
                    sitting += 1              # a false disagreement goes to the owner
        if v4:
            # no sealed canaries (they cannot be blind in a live estate): the
            # drift signal is what REAL rows reveal — a blind disagreement now,
            # a broken contract at closure. Baseline and bound DERIVED from the
            # first 300 rows (baseline + 2 s.e. of a 150-row window).
            obs.append(1 if (detected or false_dis) else 0)
            if base4 is None and len(obs) >= 300:
                base4 = sum(obs) / len(obs)
            if base4 is not None:
                w = obs[-150:]
                rate = sum(w) / len(w)
                bound4 = base4 + 2 * (base4 * (1 - base4) / 150) ** 0.5
                if rate > bound4 and not adaptive_blind:
                    adaptive_blind = True
                    if i >= drift_at and drift_seen_at is None:
                        drift_seen_at = i - drift_at
                elif rate < base4 and adaptive_blind:          # no hindsight: the detector never knows drift_at
                    adaptive_blind = False
        if kind:
            if detected:
                caught += 1
                cost += 0.5                   # rework
            else:
                stood += 1
                sitting += 0                  # found later by the owner, if at all
    return {"caught_at_audit": caught, "stood": stood, "owner_items": sitting,
            "agent_days": round(cost, 1),
            "drift_noticed_after_rows": drift_seen_at}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261005)
    ap.add_argument("--rows", type=int, default=4000)
    ap.add_argument("--plant-perfect-agent", action="store_true")
    ap.add_argument("--plant-blind-correlated", action="store_true")
    ap.add_argument("--canary-share", type=float, default=None,
                    help="canaries per queue draw (default CANARY_SHARE)")
    ap.add_argument("--canary-cost", type=float, default=1.0,
                    help="a canary's cost in row-days (1.0 = a full row; a diagnosis-only canary is less)")
    args = ap.parse_args()
    global CANARY_SHARE, CANARY_COST
    if args.canary_share is not None:
        CANARY_SHARE = args.canary_share
    CANARY_COST = args.canary_cost
    pols = ["PRESENCE", "SELF", "PREDICT", "BLIND_ALL", "COMBINED", "COMBINED_V2", "COMBINED_V3", "COMBINED_V4"]
    out = {p: run(p, args.rows, args.seed, args.plant_perfect_agent, args.plant_blind_correlated) for p in pols}
    print(f"seed {args.seed}; {args.rows} rows; agent drifts x{DRIFT} at row {args.rows // 2}")
    print(f"{'policy':10} {'caught_at_audit':>16} {'stood':>7} {'share_caught':>13} {'owner_items':>12} {'agent_days':>11} {'drift_seen':>11}")
    for p, r in out.items():
        tot = r["caught_at_audit"] + r["stood"]
        share = round(r["caught_at_audit"] / tot, 3) if tot else None
        r["share_caught"] = share
        print(f"{p:10} {r['caught_at_audit']:>16} {r['stood']:>7} {str(share):>13} {r['owner_items']:>12} "
              f"{r['agent_days']:>11} {str(r['drift_noticed_after_rows']):>11}")
    red = False
    if args.plant_perfect_agent:
        red = all(r["stood"] == 0 and r["caught_at_audit"] == 0 for r in out.values())
        print("PLANT " + ("RED (plant seen): a perfect agent leaves nothing to catch" if red else "MISSED"))
    if args.plant_blind_correlated:
        red = out["BLIND_ALL"]["caught_at_audit"] == 0
        print("PLANT " + ("RED (plant seen): a reader who shares every error catches nothing" if red else "MISSED"))
    os.makedirs(os.path.join(REPO, "artifacts"), exist_ok=True)
    path = os.path.join(REPO, OUT)
    prev = []
    if os.path.exists(path):
        try:
            prev = json.load(open(path, encoding="utf-8"))
            prev = prev if isinstance(prev, list) else [prev]
        except (OSError, ValueError):
            prev = []
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(prev + [{"seed": args.seed, "rows": args.rows,
                           "params": {"R_R": R_R, "R_M": R_M, "DRIFT": DRIFT, "P_PRED": P_PRED,
                                      "RHO_BLIND": RHO_BLIND, "P_SELF": P_SELF, "DIFF_CUT": DIFF_CUT,
                                      "CANARY": [CANARY_SHARE, CANARY_WINDOW, CANARY_BOUND]},
                           "plants": {"perfect": args.plant_perfect_agent, "rho_one": args.plant_blind_correlated},
                           "summary": out}], fh, indent=1)
    return 1 if red else 0


if __name__ == "__main__":
    raise SystemExit(main())
