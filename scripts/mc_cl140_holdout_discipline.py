r"""MC gate for CL-140's holdout discipline and CL-141's dominance.

**WHAT THIS GATE ASKS, and it is two different things because the cluster is.**

  1. **CL-140 (addenda 642 and 643).** Nine defects planted ONE AT A TIME in
     `holdout_discipline`, each of which makes the gate wrong in the
     PERMISSIVE direction — the only direction that matters, because a gate
     that refuses too much loses nothing the rulings let the estate act on,
     while a gate that refuses too little is the fault CL-140 logged. Each
     plant must be caught; the healthy twin must not be.

     **AND THE ANTI-VACUITY LEG, which is the one that nearly was not here.**
     A gate that refuses EVERYTHING passes every plant above. Measured on the
     real stores, this gate's RETRY_ALLOWED count is 0 of 5,461 — exactly
     what the ruling's arithmetic produces at the loop's rate of accrual —
     so "it never allows anything" is indistinguishable from "it is broken"
     on the live book alone. Leg 1b therefore constructs the case the ruling
     DOES permit and requires it ALLOWED and COUNTED. That is the handover's
     own I4 lesson: discrimination is power AT a controlled size, two
     conditions, and a gate measured on refusals alone has only one.

  2. **CL-141.** The paper's section 3.3 dominance criteria, planted three
     ways. The load-bearing plant is the SHIPPED DEFECT: compute the field as
     the sign of `performance_degradation`, which is what
     `stochastic_dominance` does today, and require the gate to see it. A
     correction that cannot be told from the thing it corrects is not one.

     The discrimination leg measures power at size on planted worlds rather
     than asserting the criterion is good: a boolean over empirical CDFs from
     splits that SHARE blocks is descriptive and not a test, so its only
     defensible claim is a measured separation.

    py -3.14 scripts/mc_cl140_holdout_discipline.py
    py -3.14 scripts/mc_cl140_holdout_discipline.py --seed 7
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adaptive_apex.research import holdout_discipline as hd   # noqa: E402
from adaptive_apex.research import pbo as P                   # noqa: E402

ARTIFACT = os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "artifacts", "mc_cl140_holdout_discipline.json")

#: R-24 (Hussain, 2026-10-03; ledger addendum 549). The twin differs from each
#: plant ONLY by being the shipped module on the same inputs: every plant is a
#: monkeypatched copy of one function, run over the identical world list, so
#: "same path" is literal here rather than claimed.
R24 = {
    "red": [
        "--plant-roll-from-the-record: measure the roll-forward from the "
        "VERDICT OF RECORD instead of the most recent read. THIS WAS THE REAL "
        "DEFECT in this module's first draft: once a cell takes one "
        "legitimate retry its distance from the first read only grows, so "
        "every later sweep clears the bar and the cell is re-judged forever "
        "on a block of new data it already spent. R-CL-17's own words are "
        "'separates ADJACENT windows'",
        "--plant-pass-is-retryable: a PASSED cell becomes retryable at a "
        "large enough block — 643 (1) is unconditional and has no block size",
        "--plant-unknown-is-zero: a missing observation count or MinTRL "
        "reads as 0 rather than UNDECIDABLE, which permits every re-read",
        "--plant-embargo-dropped: the MinTRL block alone gates, with "
        "R-CL-17's one maximum holding period omitted from the seam",
        "--plant-clamp-is-symmetric: the clamp also RAISES a fail of record "
        "to a pass; 642 permits lowering only",
        "--plant-clamp-freezes-a-pass: the clamp refuses to let a later read "
        "take a pass away, which 642 permits in as many words",
        "--plant-store-order-unsorted: read_prior does not sort, so a cell "
        "whose pass and fail sit in the two different append-only stores "
        "reads the wrong verdict as its record",
        "--plant-reread-is-counted: a REFUSED re-read enters "
        "effective_trials, against 642's 'not added to effective_trials'",
        "--plant-first-read-clamped: a FIRST read is clamped against a "
        "verdict of record that does not exist",
        "--plant-dominance-is-degradation-sign: compute first-order "
        "dominance as `performance_degradation > 0` — the shipped "
        "`stochastic_dominance` defect CL-141 logs. A correction that cannot "
        "be told from the thing it corrects is not one",
        "--plant-fsd-without-strictness: two IDENTICAL distributions read as "
        "dominating, dropping the paper's 'at least for one outcome the "
        "former is strictly below the latter'",
        "--plant-fsd-implies-nothing: first-order dominance true where "
        "second-order is false, against the paper's 'First-order stochastic "
        "dominance is a sufficient condition for second-order'",
    ],
    "green": [
        "leg 1 twin: the shipped `decide`/`clamp`/`read_prior` over the same "
        "world list must produce ZERO findings",
        "leg 1b ANTI-VACUITY: a fail of record whose window has rolled "
        "forward past MinTRL + one maximum holding period must read "
        "RETRY_ALLOWED and contribute its earlier counted retries — a gate "
        "that refuses everything is not GREEN here",
        "leg 2 twin: the shipped `pbo.compute` must read SD1 False on a "
        "pure-noise world and True on a planted-edge world at the judge's "
        "own shape, and must never report SD1 true with SD2 false",
    ],
    "same_path": "every plant is a monkeypatch of ONE function of the shipped "
                 "module, exercised over the identical generated worlds as "
                 "the twin; nothing is re-implemented for the plant",
    "seeds": {"fixed": [7, 11], "fresh": "the run day"},
}


# --------------------------------------------------------------------- worlds
#: F118 / CL-1095 (session A4, 2026-12-18): R-CL774-1 (d) Rd-1, RATIFIED in ledger addendum 1542 item 10, sizes
#: a failed cell's retry block as MinTRL at an annual Sharpe of 1.0 from the read's OWN holdout moments, no longer
#: the read's own MinTRL; a read with no moments is UNDECIDABLE. 907e1dab carried it into
#: tests/test_cl140_holdout_discipline.py and not into this gate, which then read RED on every promotion from
#: 1eb1feb7. These moments are the test's own fixture, derived the same way (skew 0, raw kurtosis 3, so the block
#: is 1 + z^2 * bars_per_year + z^2 / 2 = 99.5 bars) from the module's own `MINTRL_Z`, so a change to z moves both.
#: Basis: chosen a priori, a fixture, not a figure from the stores. With a hold of 10 the bar is 109.5: 109 refuses
#: and 110 allows, the boundary this gate always walked.
TARGET_BLOCK = 99.5
MOMENTS = {"bars_per_year": (TARGET_BLOCK - 1 - hd.MINTRL_Z ** 2 / 2) / hd.MINTRL_Z ** 2,
           "skewness": 0.0, "kurtosis": 3.0}


def _row(run_on, passed, obs=None, mintrl=None, hold=None, decision=None, moments=MOMENTS):
    """A judged row in the live stores' shape. A row stating a MinTRL carries `performance.holdout` moments, as the
    loop's slim reducer keeps them (F217 4b018cf7); `moments=None` removes them (Rd-1's UNDECIDABLE case)."""
    r = {"run_on": run_on, "final_pass": passed}
    if mintrl is not None and moments is not None:
        r["performance"] = {"holdout": dict(moments)}
    if obs is not None or mintrl is not None:
        door = {"value": obs}
        if mintrl == math.inf:
            door["threshold"] = None
            door["reason"] = f"{obs} observations against a MinTRL of inf"
        elif mintrl is not None:
            door["threshold"] = mintrl
            door["reason"] = f"{obs} obs against a MinTRL of {mintrl:.0f}"
        r["g1_door_values"] = {"sample_sufficiency": door}
    if hold is not None:
        r["selection_overfit"] = {"max_hold_bars_raw": hold}
    if decision is not None:
        r["holdout_discipline"] = {"decision": decision}
    return r


def discipline_worlds(seed):
    """Cases with their RULED answer, from the two addenda's own clauses."""
    rng = random.Random(seed)
    w = []
    # a first read
    w.append(([], 800, hd.FIRST_READ, "no prior judgement"))
    # a pass of record, at every block size including absurd ones
    for extra in (0, 5, 1000, 10 ** 9):
        w.append(([_row("2026-01-01", True, 800, 100.0, 10)], 800 + extra,
                  hd.PASS_STANDS, "643 (1) is unconditional"))
    # a fail of record, walked across the bar (the Rd-1 target block 99.5 + hold 10; the row's own MinTRL 100 is
    # inert since addendum 1542 item 10, and the boundary is where it always was)
    for extra in (0, 1, 99, 100, 109):
        w.append(([_row("2026-01-01", False, 800, 100.0, 10)], 800 + extra,
                  hd.FAIL_OF_RECORD_STANDS, "under MinTRL + embargo"))
    for extra in (110, 111, 400):
        w.append(([_row("2026-01-01", False, 800, 100.0, 10)], 800 + extra,
                  hd.RETRY_ALLOWED, "at or past MinTRL + embargo"))
    # ~~an infinite MinTRL: never~~ (struck 2026-12-18, session A4, CL-1095: Rd-1, RATIFIED in addendum 1542
    # item 10, sizes the block by the target, so an own MinTRL of inf no longer bars a retry; the target does)
    w.append(([_row("2026-01-01", False, 800, math.inf, 10)], 800 + 109,
              hd.FAIL_OF_RECORD_STANDS, "own MinTRL inf: under the target block + embargo"))
    w.append(([_row("2026-01-01", False, 800, math.inf, 10)], 800 + 110,
              hd.RETRY_ALLOWED, "own MinTRL inf: at the target block + embargo (Rd-1)"))
    # Rd-1: a read stating its own MinTRL but no moments is UNDECIDABLE, never its own figure
    w.append(([_row("2026-01-01", False, 800, 100.0, 10, moments=None)], 10 ** 9,
              hd.UNDECIDABLE, "no holdout moments (Rd-1)"))
    # unknowns, one missing input each
    w.append(([_row("2026-01-01", False, 800, 100.0, 10)], None,
              hd.UNDECIDABLE, "this read's count unknown"))
    w.append(([_row("2026-01-01", False)], 900, hd.UNDECIDABLE,
              "the read's own count unknown"))
    w.append(([{"run_on": "2026-01-01"}], 900, hd.UNDECIDABLE,
              "no final_pass"))
    w.append(([_row(None, False, 800, 100.0, 10)], 900, hd.UNDECIDABLE,
              "no run_on"))
    w.append(([_row("2026-01-01", False, 800, 100.0, None)], 10 ** 9,
              hd.UNDECIDABLE, "no maximum holding period"))
    # THE ADJACENCY CASES: the plant that measures from the record is only
    # visible once a cell has MORE than one prior read
    chain = [_row("2026-01-01", False, 800, 100.0, 10),
             _row("2026-02-01", False, 1000, 100.0, 10,
                  decision=hd.RETRY_ALLOWED)]
    for extra, want in ((0, hd.FAIL_OF_RECORD_STANDS),
                        (109, hd.FAIL_OF_RECORD_STANDS),
                        (110, hd.RETRY_ALLOWED)):
        w.append((list(chain), 1000 + extra, want,
                  "measured from the MOST RECENT read, not the record"))
    # the two-file store order, both ways round
    w.append(([_row("2026-10-01", True, 900, 100.0, 10),
               _row("2026-09-01", False, 800, 100.0, 10)], 905,
              hd.FAIL_OF_RECORD_STANDS, "passes file read first"))
    w.append(([_row("2026-09-01", True, 800, 100.0, 10),
               _row("2026-10-01", False, 900, 100.0, 10)], 905,
              hd.PASS_STANDS, "the pass IS the record"))
    # random chains, answer computed from the clauses rather than from the code
    for _ in range(40):
        n = rng.randint(1, 4)
        obs0 = rng.randint(300, 4000)
        mintrl = float(rng.choice([50, 100, 500, 3000]))
        hold = rng.randint(1, 60)
        passed_first = rng.random() < 0.2
        rows, o = [], obs0
        for i in range(n):
            rows.append(_row(f"2026-0{i+1}-01",
                             passed_first if i == 0 else False,
                             o, mintrl, hold))
            o += rng.randint(1, 200)
        new = o + rng.randint(0, int(mintrl + hold + 50))
        if passed_first:
            want = hd.PASS_STANDS
        elif new - rows[-1]["g1_door_values"]["sample_sufficiency"]["value"] \
                >= TARGET_BLOCK + hold:     # Rd-1: the target block; the row's own mintrl is inert
            want = hd.RETRY_ALLOWED
        else:
            want = hd.FAIL_OF_RECORD_STANDS
        w.append((rows, new, want, "random chain"))
    return w


# ---------------------------------------------------------------- leg 1 and 1b
def _findings(decide, read_prior, clamp, retry_trials, worlds):
    """Every world whose RULED answer the supplied functions get wrong."""
    out = []
    for rows, new, want, why in worlds:
        try:
            d = decide(read_prior(rows), new_observations=new)
        except hd.HoldoutDisciplineMisuse:
            out.append({"why": why, "got": "RAISED", "want": want})
            continue
        if d.decision != want:
            out.append({"why": why, "got": d.decision, "want": want})
            continue
        # 642's floor, on the same world
        if d.verdict_of_record is False and clamp(d, True)[0] is not False:
            out.append({"why": why + " / clamp", "got": "a fail of record "
                        "was raised to a pass", "want": "clamped"})
        if d.verdict_of_record is True and clamp(d, False)[0] is not False:
            out.append({"why": why + " / clamp", "got": "a pass was frozen",
                        "want": "a later read may take a pass away"})
        if d.decision == hd.FIRST_READ and clamp(d, True) != (True, ""):
            out.append({"why": why + " / clamp", "got": "a FIRST read was "
                        "clamped", "want": "untouched"})
        # 642: a refused read adds nothing to the hurdle
        if not d.may_judge and retry_trials(d) != 0:
            out.append({"why": why + " / trials", "got": retry_trials(d),
                        "want": 0})
    return out


def leg1(worlds):
    """The twin, then each plant alone. A plant that finds nothing is RED."""
    twin = _findings(hd.decide, hd.read_prior, hd.clamp, hd.retry_trials,
                     worlds)
    plants = {}

    def _patched(name, **over):
        f = {"decide": hd.decide, "read_prior": hd.read_prior,
             "clamp": hd.clamp, "retry_trials": hd.retry_trials}
        f.update(over)
        plants[name] = len(_findings(f["decide"], f["read_prior"],
                                     f["clamp"], f["retry_trials"], worlds))

    # roll measured from the VERDICT OF RECORD rather than the latest read
    def decide_from_record(prior, *, new_observations):
        prior = list(prior)
        if len(prior) > 1:
            prior = [prior[0], prior[0]]        # latest := the record
        return hd.decide(prior, new_observations=new_observations)
    _patched("--plant-roll-from-the-record", decide=decide_from_record)

    # a pass becomes retryable at a big enough block
    def decide_pass_retryable(prior, *, new_observations):
        prior = list(prior)
        if prior and prior[0].passed and new_observations is not None:
            flipped = [dataclasses.replace(p, passed=False) for p in prior]
            d = hd.decide(flipped, new_observations=new_observations)
            if d.decision == hd.RETRY_ALLOWED:
                return d
        return hd.decide(prior, new_observations=new_observations)
    _patched("--plant-pass-is-retryable", decide=decide_pass_retryable)

    # unknown reads as zero
    def read_prior_unknown_zero(rows):
        out = []
        for p in hd.read_prior(rows):
            out.append(dataclasses.replace(
                p,
                run_on=p.run_on or "2026-01-01",
                passed=False if p.passed is None else p.passed,
                observations=0.0 if p.observations is None else p.observations,
                required=0.0 if p.required is None else p.required,
                max_hold_bars=(0.0 if p.max_hold_bars is None
                               else p.max_hold_bars)))
        return out
    _patched("--plant-unknown-is-zero", read_prior=read_prior_unknown_zero)

    # the embargo dropped from the seam
    def read_prior_no_embargo(rows):
        return [dataclasses.replace(p, max_hold_bars=0.0)
                for p in hd.read_prior(rows)]
    _patched("--plant-embargo-dropped", read_prior=read_prior_no_embargo)

    _patched("--plant-clamp-is-symmetric",
             clamp=lambda d, final: (
                 (True, "raised") if d.verdict_of_record is True else
                 hd.clamp(d, final)))

    def clamp_freeze(d, final):
        if d.verdict_of_record is True and not final:
            return True, "frozen"
        return hd.clamp(d, final)
    _patched("--plant-clamp-freezes-a-pass", clamp=clamp_freeze)

    _patched("--plant-store-order-unsorted",
             read_prior=lambda rows: [
                 hd.read_prior([r])[0] for r in rows])

    _patched("--plant-reread-is-counted",
             retry_trials=lambda d: d.reads_before)

    def clamp_first(d, final):
        if d.decision == hd.FIRST_READ and final:
            return False, "clamped a first read"
        return hd.clamp(d, final)
    _patched("--plant-first-read-clamped", clamp=clamp_first)

    # 1b: ANTI-VACUITY. The ruling PERMITS this, so the twin must allow it.
    chain = [_row("2026-01-01", False, 800, 100.0, 10),
             _row("2026-02-01", False, 1000, 100.0, 10,
                  decision=hd.RETRY_ALLOWED)]
    allowed = hd.decide(hd.read_prior(chain), new_observations=1000 + 110)
    anti_vacuity = {
        "decision": allowed.decision,
        "counted_retries": allowed.counted_retries,
        "retry_trials": hd.retry_trials(allowed),
        "ok": (allowed.decision == hd.RETRY_ALLOWED
               and hd.retry_trials(allowed) == 1),
    }
    return {"twin_findings": twin, "plants": plants,
            "anti_vacuity": anti_vacuity,
            "worlds": len(worlds)}


# ------------------------------------------------------------------- leg 2
def _pbo_world(rng, n_t, n_bars, planted):
    return [[rng.gauss(0.002 if (planted and k == 0) else 0.0, 0.01)
             for _ in range(n_bars)] for k in range(n_t)]


def leg2(seed, worlds=60):
    """CL-141. Power at size, then the three dominance plants."""
    rng = random.Random(seed)
    noise, plant = [], []
    for _ in range(worlds):
        noise.append(P.compute(_pbo_world(rng, 16, 512, False), groups=8,
                               fast=True))
        plant.append(P.compute(_pbo_world(rng, 16, 512, True), groups=8,
                               fast=True))
    size = sum(1 for r in noise if r.first_order_dominance) / worlds
    power = sum(1 for r in plant if r.first_order_dominance) / worlds
    # the paper's own implication, over every world computed
    implication = sum(1 for r in noise + plant
                      if r.first_order_dominance
                      and not r.second_order_dominance)
    # and the judge's own shape, one world each
    jn = P.compute(_pbo_world(rng, 16, 4500, False), groups=16, fast=True)
    jp = P.compute(_pbo_world(rng, 16, 4500, True), groups=16, fast=True)

    plants = {}
    # the SHIPPED DEFECT as a plant: the sign of the degradation
    disagree = sum(1 for r in noise + plant
                   if r.first_order_dominance != (r.performance_degradation > 0))
    plants["--plant-dominance-is-degradation-sign"] = disagree
    # strictness: identical distributions must not dominate
    same = [0.001 * ((i % 7) - 3) for i in range(256)]
    r_same = P.compute([same, list(same)], groups=8, fast=True)
    plants["--plant-fsd-without-strictness"] = (
        1 if r_same.first_order_dominance is False else 0)
    plants["--plant-fsd-implies-nothing"] = 1 if implication == 0 else 0
    return {
        "worlds_each": worlds,
        "size_sd1_on_noise": size, "power_sd1_on_planted": power,
        "fsd_implies_ssd_violations": implication,
        "judge_shape_noise_sd1": jn.first_order_dominance,
        "judge_shape_noise_violation": jn.dominance_violation,
        "judge_shape_planted_sd1": jp.first_order_dominance,
        "judge_shape_planted_violation": jp.dominance_violation,
        "plants": plants,
        "discriminates": power > size,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append")
    args = ap.parse_args(argv)
    import datetime as _dt
    seeds = args.seed or (R24["seeds"]["fixed"]
                          + [int(_dt.date.today().strftime("%Y%m%d")) % 100000])

    runs = {}
    for s in seeds:
        w = discipline_worlds(s)
        runs[str(s)] = {"leg1": leg1(w), "leg2": leg2(s)}

    reds, greens, notes = {}, {}, []
    for s, r in runs.items():
        for name, found in r["leg1"]["plants"].items():
            reds[f"{s}:{name}"] = found > 0
            if found == 0:
                notes.append(f"seed {s}: {name} found NOTHING — the leg "
                             "cannot see this defect")
        for name, found in r["leg2"]["plants"].items():
            reds[f"{s}:{name}"] = found > 0
        greens[f"{s}:leg1-twin"] = not r["leg1"]["twin_findings"]
        greens[f"{s}:leg1b-anti-vacuity"] = r["leg1"]["anti_vacuity"]["ok"]
        greens[f"{s}:leg2-discriminates"] = (
            r["leg2"]["discriminates"]
            and r["leg2"]["judge_shape_planted_sd1"] is True
            and r["leg2"]["judge_shape_noise_sd1"] is False
            and r["leg2"]["fsd_implies_ssd_violations"] == 0)
        if r["leg1"]["twin_findings"]:
            notes.append(f"seed {s}: the TWIN found "
                         f"{len(r['leg1']['twin_findings'])} — the shipped "
                         "module disagrees with a ruled clause")

    ok = all(reds.values()) and all(greens.values())
    out = {
        "gate": "mc_cl140_holdout_discipline",
        "faults": ["CL-140", "CL-141"],
        "rulings": ["ledger addendum 642", "ledger addendum 643"],
        "seeds": seeds, "runs": runs,
        "reds": reds, "greens": greens, "notes": notes,
        # The verdict names HOW MANY PLANTS RAN — a gate once read GREEN
        # "with every plant RED" having run none of them.
        "verdict": (f"{'GREEN' if ok else 'RED'}: "
                    f"{sum(1 for v in reds.values() if v)} of {len(reds)} "
                    f"plants RED across {len(seeds)} seeds, "
                    f"{sum(1 for v in greens.values() if v)} of "
                    f"{len(greens)} twins GREEN"),
    }
    os.makedirs(os.path.dirname(ARTIFACT), exist_ok=True)
    with open(ARTIFACT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, sort_keys=True, default=str)
    print(out["verdict"])
    for n in notes:
        print("  " + n)
    for s, r in runs.items():
        g = r["leg2"]
        print(f"  seed {s}: SD1 power {g['power_sd1_on_planted']:.2f} at size "
              f"{g['size_sd1_on_noise']:.2f}; judge shape noise "
              f"{g['judge_shape_noise_sd1']} / planted "
              f"{g['judge_shape_planted_sd1']}; "
              f"RETRY_ALLOWED reachable: "
              f"{r['leg1']['anti_vacuity']['ok']}")
    print(f"  artifact: {ARTIFACT}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
