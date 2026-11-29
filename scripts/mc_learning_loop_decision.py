"""BREAK-TEST: is the learning loop's missing piece a RESOLUTION SEAM?

Built to REFUTE the proposal, not to support it — the precedent is
`scripts/mc_grey_writer_decision.py`, whose first run found two defects in
ITSELF before it found anything about its subject. Both of those defects are
guarded here BY NAME:

  * **THE MIRROR.** A harness that names the thing it hunts for will find
    itself. Every search below excludes this file by path, and ARM 1 asserts
    the exclusion actually fired rather than trusting it.
  * **THE SILENT PASS.** An arm that produces no output is not a pass. Every
    arm returns a verdict token and `main` refuses to print a summary if any
    arm returned nothing.

THE PROPOSAL UNDER TEST
=======================
*The estate makes a numeric, falsifiable prediction at creation — `g3`,
predicted retention (OOS/IS) — and has never once scored it against what the
strategy actually did. Build the SEAM that resolves a creation prediction
against its testing outcome, reusing `runtime/prediction_ledger.py` rather
than building a sixth ledger.*

Each arm can kill it:

  ARM 1  DUPLICATE (R-002)   — does a resolution seam already exist?
  ARM 2  OVERLAP             — how many predictions have a tested counterpart?
  ARM 3  OUTCOME COMPUTABLE  — can the realised side actually be measured?
  ARM 4  SCALE               — are predicted and realised on one scale?
  ARM 5  ABLATION            — does anything consume a resolved prediction?
  ARM 6  POWER               — what could n predictions actually establish?

DETERMINISM: no clock in any decision path; dates ride on the rows. No
randomness. Read-only — this script writes nothing outside its own stdout.

Usage:
    python scripts/mc_learning_loop_decision.py
"""

from __future__ import annotations

import json
import pathlib
import re
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

SELF = pathlib.Path(__file__).resolve()

BG_PASSES = REPO / "data" / "loop_state" / "bg_passes.jsonl"
TESTER_TELEMETRY = REPO / "data" / "tester" / "telemetry.jsonl"
TESTER_REGISTRY = REPO / "data" / "tester" / "registry.jsonl"
CALIBRATION = REPO / "data" / "calibration" / "judge_calibration.jsonl"
LESSONS = REPO / "data" / "forward" / "lessons.jsonl"
FORWARD_TELEMETRY = REPO / "data" / "forward" / "telemetry.jsonl"

SEARCH_ROOTS = ("adaptive_apex", "scripts", "tools")


def _rows(path):
    p = pathlib.Path(path)
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines()
            if l.strip()]


def _py_files():
    """Every .py under the search roots EXCEPT this harness (the mirror)."""
    out, excluded = [], 0
    for root in SEARCH_ROOTS:
        for f in (REPO / root).rglob("*.py"):
            if f.resolve() == SELF:
                excluded += 1
                continue
            if "__pycache__" in f.parts or "legend" in f.parts:
                continue
            out.append(f)
    return out, excluded


def _grep(pattern, files):
    rx = re.compile(pattern)
    hits = []
    for f in files:
        try:
            text = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for i, line in enumerate(text.splitlines(), 1):
            if rx.search(line):
                hits.append((f.relative_to(REPO).as_posix(), i, line.strip()))
    return hits


# --------------------------------------------------------------------- ARM 1

def arm1_duplicate():
    """R-002: if a resolution seam exists, this proposal is a second copy."""
    print("ARM 1 — DUPLICATE CHECK (R-002). Does the seam already exist?")
    files, excluded = _py_files()
    if excluded != 1:
        print(f"   HARNESS DEFECT: self-exclusion fired {excluded} times, "
              "expected exactly 1. The mirror is not guarded; arm void.")
        return "VOID"
    print(f"   searched {len(files)} files under {list(SEARCH_ROOTS)}; "
          f"excluded self ({SELF.name}) — mirror guard fired.")

    # A seam must do BOTH: read a creation prediction AND resolve it.
    reads_g3 = _grep(r'\bg3\b.*(?:predicted|retention)|g3_predicted_retention|'
                     r'["\']g3["\']', files)
    # DEFECT FOUND BY RUN 1, KEPT AS A NOTE: the first pattern here was
    # `\.resolve\(`, which matches `pathlib.Path.resolve()` — 107 files, none
    # of them about predictions. A pattern loose enough to hit the standard
    # library is not a search, it is a wall of noise that reads as a finding.
    # The pattern now names the prediction ledger's own API.
    resolves = _grep(r'prediction_ledger|PredictionLedger|prediction_scored|'
                     r'PredictionState|variance_attributed_to', files)
    both = {h[0] for h in reads_g3} & {h[0] for h in resolves}
    print(f"   files naming a creation prediction (g3): {len({h[0] for h in reads_g3})}")
    for f in sorted({h[0] for h in reads_g3}):
        print(f"       {f}")
    print(f"   files resolving a prediction: {len({h[0] for h in resolves})}")
    for f in sorted({h[0] for h in resolves}):
        print(f"       {f}")
    print(f"   files doing BOTH (a seam would be here): {sorted(both) or 'NONE'}")
    if both:
        print("   -> RED: a seam may already exist. READ THOSE FILES BEFORE "
              "BUILDING.")
        return "RED"
    print("   -> GREEN for the proposal: no module both reads a creation "
          "prediction and resolves one. Not a duplicate.")
    return "GREEN"


# --------------------------------------------------------------------- ARM 2

def arm2_overlap():
    """How many creation predictions have a tested counterpart TODAY?"""
    print("\nARM 2 — OVERLAP. A seam with nothing to resolve is a no-op.")
    passes = _rows(BG_PASSES)
    per = [r for r in _rows(TESTER_TELEMETRY) if r.get("shape") == "period"]
    tested = {r["strategy_id"] for r in per}
    predicted = {r["strategy_id"]: r.get("g3") for r in passes}
    with_pred = {k for k, v in predicted.items() if v is not None}

    print(f"   creation pass records (bg_passes.jsonl): {len(passes)}")
    print(f"     of those carrying a g3 prediction: {len(with_pred)}")
    print(f"   strategies with T1 period rows: {len(tested)}")
    resolvable = sorted(tested & with_pred)
    print(f"   RESOLVABLE TODAY (predicted AND tested): {len(resolvable)}")
    for s in resolvable:
        n = sum(1 for r in per if r["strategy_id"] == s)
        print(f"       {s}: g3={predicted[s]:.4f}, {n} T1 periods")
    orphan_tested = sorted(tested - with_pred)
    if orphan_tested:
        print(f"   tested with NO creation prediction: {orphan_tested}")

    # The calibration file is the OTHER candidate prediction source.
    cal = {r["strategy_id"] for r in _rows(CALIBRATION)}
    print(f"   judge_calibration.jsonl strategies: {len(cal)}; "
          f"overlap with tested: {len(cal & tested)}")
    if not (cal & tested):
        print("       -> the calibration file is a DISJOINT population. It is "
              "not the prediction source for anything under test.")

    if not resolvable:
        print("   -> RED: nothing is resolvable. The seam would be a "
              "certified no-op. PROPOSAL REFUTED.")
        return "RED"
    print(f"   -> GREEN, at n={len(resolvable)}. Small, but not zero.")
    return "GREEN"


# --------------------------------------------------------------------- ARM 3

def arm3_outcome_computable():
    """Can the REALISED side be measured, or has the silent zero eaten it?"""
    print("\nARM 3 — OUTCOME COMPUTABLE. A prediction cannot resolve against "
          "an outcome that was never recorded.")
    per = [r for r in _rows(TESTER_TELEMETRY) if r.get("shape") == "period"]
    passes = {r["strategy_id"]: r for r in _rows(BG_PASSES)}
    by = {}
    for r in per:
        by.setdefault(r["strategy_id"], []).append(r)

    usable, dead = [], []
    for sid in sorted(by):
        scores = [r.get("running_score") for r in by[sid]]
        zeros = sum(1 for s in scores if s == 0.0)
        nonzero = [s for s in scores if (isinstance(s, (int, float)) and s != 0.0)]
        nulls = sum(1 for s in scores if s is None)
        flag = "USABLE" if nonzero else "NO OUTCOME"
        (usable if nonzero else dead).append(sid)
        print(f"   {sid}: {len(scores)} rows | zeros {zeros} "
              f"({zeros/len(scores)*100:.0f}%) | nulls {nulls} | "
              f"nonzero {len(nonzero)} -> {flag}"
              + (f" | in bg_passes: {sid in passes}"))
    total = len(per)
    z = sum(1 for r in per if r.get("running_score") == 0.0)
    print(f"   ACROSS ALL {total} period rows: {z} are exactly 0.0 "
          f"({z/total*100:.1f}%).")
    print("   WHAT 0.0 MEANS HERE: `t1_paper.paper_running_score` returns "
          "None below 20 equity points and None on zero variance — a RULED "
          "refusal ('a score on a handful of bars is noise wearing a "
          "number'). `scripts/t1_paper_run.py:110` converts that None to "
          "0.0. The refusal is discarded at the call site.")
    if dead:
        print(f"   -> AMBER: {len(dead)} of {len(by)} strategies have NO "
              f"recoverable outcome: {dead}. Their predictions cannot "
              "resolve until the silent zero is fixed and new periods run.")
        return "AMBER"
    print("   -> GREEN: every tested strategy has a measurable outcome.")
    return "GREEN"


# --------------------------------------------------------------------- ARM 4

def arm4_scale():
    """Are predicted and realised retention on the SAME scale?"""
    print("\nARM 4 — SCALE. A ratio against the wrong denominator is a "
          "number that looks like evidence.")
    print("   g3 = out_of_sample_score / in_sample_score "
          "(research/judge.py:g3_predicted_retention).")
    print("   Its inputs at the call site (scripts/loop_background.py:539) "
          "are m_dev and mean(held).")
    passes = _rows(BG_PASSES)
    keys = set()
    for r in passes:
        keys |= set(r)
    print(f"   keys persisted in a pass row: {sorted(keys)}")
    need = {"g3_in_sample", "g3_out_of_sample", "m_dev", "g2_sharpe"}
    have = need & keys
    print(f"   of the denominator-bearing keys {sorted(need)}, persisted: "
          f"{sorted(have) or 'NONE'}")
    print("   the T1 side is PAPER_WEIGHT * annualised Sharpe "
          "(testing/t1_paper.py:214) — a 0.5-weighted Sharpe, NOT the g2 "
          "creation score and NOT the in-sample score g3 divided by.")
    if not have:
        print("   -> RED ON THE NAIVE FORM: realised retention CANNOT be put "
              "on g3's scale from what is on disk. The prediction was "
              "persisted; its inputs were not. Any seam that divides a paper "
              "Sharpe by g2_creation_score is comparing two different "
              "quantities and would score the judge against noise.")
        return "RED"
    print("   -> GREEN: the denominator is on disk.")
    return "GREEN"


# --------------------------------------------------------------------- ARM 5

def arm5_ablation():
    """Does anything today consume a RESOLVED prediction? If not, what is
    the cost of never building this?"""
    print("\nARM 5 — ABLATION. What is consuming resolved predictions now?")
    files, _ = _py_files()
    consumers = _grep(r'latest_resolved_for|\.unresolved\(\)|causes_on_record',
                      files)
    prod = [h for h in consumers if not h[0].startswith("tests/")]
    print(f"   call sites of the ledger's read API: {len(consumers)}")
    for f, i, line in consumers:
        print(f"       {f}:{i}  {line[:90]}")

    lessons = _rows(LESSONS)
    unresolved = [r for r in lessons if not r.get("resolved")]
    causes = {}
    for r in lessons:
        causes[str(r.get("cause"))] = causes.get(str(r.get("cause")), 0) + 1
    print(f"   lesson ledger: {len(lessons)} lessons, "
          f"{len(unresolved)} UNRESOLVED "
          f"({len(unresolved)/max(len(lessons),1)*100:.1f}%)")
    print(f"     causes: {sorted(causes.items(), key=lambda kv: -kv[1])}")
    fwd = _rows(FORWARD_TELEMETRY)
    print(f"   decay-monitor intake (data/forward/telemetry.jsonl): "
          f"{len(fwd)} row(s); kinds "
          f"{sorted({r.get('kind') for r in fwd})}")
    print("   -> the router's intake has never received a REAL row, and the "
          "lesson ledger is a backlog, not a loop. The cost of not building "
          "is that this stays true.")
    return "GREEN" if lessons else "VOID"


# --------------------------------------------------------------------- ARM 6

def arm6_power():
    """What could n resolved predictions actually establish? Overclaiming
    here is the failure mode this arm exists to catch."""
    print("\nARM 6 — POWER. What would the seam let us CONCLUDE, honestly?")
    passes = _rows(BG_PASSES)
    per = [r for r in _rows(TESTER_TELEMETRY) if r.get("shape") == "period"]
    tested = {r["strategy_id"] for r in per}
    with_pred = {r["strategy_id"] for r in passes if r.get("g3") is not None}
    n = len(tested & with_pred)
    by = {}
    for r in per:
        by.setdefault(r["strategy_id"], []).append(r)
    live = sum(1 for s in (tested & with_pred)
               if any(isinstance(r.get("running_score"), (int, float))
                      and r.get("running_score") != 0.0
                      for r in by[s]))
    print(f"   predictions resolvable in principle: {n}")
    print(f"   of those with ANY measurable outcome today: {live}")
    print("   a calibration claim about the judge needs a DISTRIBUTION of "
          "resolved predictions, not a handful. At this n the seam "
          "establishes NOTHING about whether g3 is any good.")
    print("   what it DOES establish: the loop closes, and every future "
          "creation pass adds one scorable row without further work. That "
          "is a START-THE-CLOCK build, and claiming more would be "
          "overclaiming.")
    return "GREEN" if n else "RED"


# --------------------------------------------------------------------- ARM 7

def arm7_predictor_sanity():
    """Is g3 a well-behaved predictor AT ALL? If not, the seam would be
    built to score a number that cannot be right.

    R1 — BASIS: **primary source cited**, McLean & Pontiff (2016), already
    cited by `research/edge_decay.py` for exactly this quantity: ~26% lower
    out-of-sample on the same method and later data, across 97 reconstructed
    predictors. That is a retention of ~0.74. It is the estate's OWN cited
    prior for what an honest OOS/IS ratio looks like.
    """
    print("\nARM 7 — PREDICTOR SANITY. Is g3 well-behaved before we score it?")
    vals = []
    for r in _rows(BG_PASSES):
        if r.get("g3") is not None:
            vals.append((r["strategy_id"], float(r["g3"])))
    for r in _rows(CALIBRATION):
        if r.get("g3_predicted_retention") is not None:
            vals.append((r["strategy_id"], float(r["g3_predicted_retention"])))
    if not vals:
        print("   no g3 values on disk; arm void.")
        return "VOID"
    xs = sorted(v for _, v in vals)
    n = len(xs)
    print(f"   g3 values on disk: {n} (bg_passes + judge_calibration)")
    print(f"   min {xs[0]:.3f} | median {xs[n//2]:.3f} | max {xs[-1]:.3f}")
    neg = [v for v in xs if v < 0]
    over1 = [v for v in xs if v > 1.0]
    over2 = [v for v in xs if v > 2.0]
    print(f"   NEGATIVE (OOS lost money while IS made it): {len(neg)} "
          f"({len(neg)/n*100:.0f}%), min {min(neg) if neg else 'n/a'}")
    print(f"   > 1.0 (OOS BEATS in-sample): {len(over1)} "
          f"({len(over1)/n*100:.0f}%)")
    print(f"   > 2.0 (OOS more than doubles in-sample): {len(over2)} "
          f"({len(over2)/n*100:.0f}%)")
    print("   PRIOR (McLean & Pontiff 2016, cited by research/edge_decay.py): "
          "97 predictors, ~26% lower out-of-sample => retention ~0.74.")
    print("   `judge.g3_predicted_retention` guards in_sample <= 0 and "
          "returns None. It does NOT guard in_sample NEAR zero, so the "
          "ratio is unbounded: a near-zero denominator manufactures a "
          "spectacular retention out of noise.")
    if len(over1) / n > 0.25:
        print(f"   -> RED ON THE PREDICTOR: {len(over1)/n*100:.0f}% of "
              "predictions claim the edge GROWS out of sample, against a "
              "cited prior that it shrinks by a quarter. Scoring this "
              "predictor is still worth doing — but the seam must record "
              "the denominator so an implausible ratio can be told from a "
              "real one, which is ARM 4's fix, not a separate one.")
        return "RED"
    print("   -> GREEN: the distribution is not obviously pathological.")
    return "GREEN"


def main() -> None:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    arms = [("1 duplicate", arm1_duplicate), ("2 overlap", arm2_overlap),
            ("3 outcome", arm3_outcome_computable), ("4 scale", arm4_scale),
            ("5 ablation", arm5_ablation), ("6 power", arm6_power),
            ("7 predictor", arm7_predictor_sanity)]
    verdicts = {}
    for name, fn in arms:
        verdicts[name] = fn()

    # THE SILENT-PASS GUARD: an arm that returned nothing did not pass.
    missing = [k for k, v in verdicts.items() if not v]
    print("\n" + "=" * 70)
    if missing:
        print(f"HARNESS REFUSES TO SUMMARISE: arms {missing} returned no "
              "verdict. An empty arm is not a pass — it is an arm that did "
              "not run. Fix it before reading anything above as evidence.")
        raise SystemExit(2)
    print("VERDICTS:", json.dumps(verdicts))
    reds = [k for k, v in verdicts.items() if v == "RED"]
    print(f"REFUTING ARMS: {reds or 'none'}")


if __name__ == "__main__":
    main()
