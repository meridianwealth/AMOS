"""Two strategies must not produce the same result. MAF05's rule, enforced.

**THE FAILURE THIS CATCHES, TWICE NOW.**

MAF05 (2026-08-21) ran `rule_ma_cross` — the same function, grid and
parameterisation as S096 — and produced byte-identical results for two
different strategies. It was retracted with the ruling that *"a strategy
tested as something else is not a weak result; it is not a result."*

`backtest_all_runnable.py` (2026-08-25) then did it 74 times. Its family
classifier mapped S198 "ROC Momentum", S211 "SPY trend 200dma" and S168
"Momentum 20d high" all to `ts_momentum`, ran one 252-bar rule on one basket,
and recorded the answer against each id. **74 strategies, 19 distinct KC1
values, 63 sharing a result with another.** All 72 rows were retracted.

**WHY A TEST AND NOT A RULE.** The rule already existed — MAF05's retraction
states it plainly — and the same author broke it at 74x scale four days later.
A failing test is not more virtuous, only harder to walk past.

WHAT THIS DELIBERATELY DOES NOT DO
===================================
It does not forbid two strategies from having similar numbers. Two genuinely
different rules can land close together, and a tolerance would be a guess.
It forbids IDENTICAL ones, which is what a shared code path produces: the
duplicates above agreed to every decimal because they were the same
computation.
"""
import collections
import json
import pathlib
import re

import pytest

REPO = pathlib.Path(__file__).resolve().parent.parent
BACKTESTS = REPO / "data" / "backtests"

#: A row superseded by a retraction is evidence of the defect, not an
#: instance of it. Matched on the retraction rows' own run-id convention.
RETRACTED = re.compile(r"RETRACTION|SUPERSESSION", re.I)


def standing_rows():
    """The last non-retracted row per strategy — what the estate CLAIMS."""
    out = {}
    for path in sorted(BACKTESTS.glob("*/post_test.jsonl")):
        rows = [json.loads(line) for line in
                path.read_text(encoding="utf-8").splitlines() if line.strip()]
        if not rows:
            continue
        sid = rows[-1].get("strategy_id")
        # A strategy whose LAST row is a retraction is claiming nothing.
        if RETRACTED.search(rows[-1].get("run_id") or ""):
            continue
        retracted_ids = {r.get("run_id") for r in rows
                         if RETRACTED.search(r.get("run_id") or "")}
        live = [r for r in rows
                if not RETRACTED.search(r.get("run_id") or "")]
        if live and sid:
            out[sid] = live[-1]
    return out


def test_no_two_strategies_claim_an_identical_kc1():
    """**THE GUARD.** Identical to the decimal is a shared code path, not a
    coincidence — and it means one of the two was tested as the other."""
    rows = standing_rows()
    by_value = collections.defaultdict(list)
    for sid, row in rows.items():
        kc1 = row.get("measured", {}).get("return_over_maxdd")
        if not isinstance(kc1, str):
            continue
        # **EXTRACT THE RATIO, NOT THE FLOOR.** Both runner formats put
        # "1.25x floor" in the same string, so a bare `([-0-9.]+)x` matches
        # the floor on every run and reports every strategy as a clash —
        # which it did, on the first execution of this test.
        m = (re.search(r"=\s*([-0-9.]+)x\s+against", kc1)
             or re.search(r"ratio\s+([-0-9.]+)\s+vs", kc1))
        if m:
            by_value[m.group(1)].append(sid)
    clashes = {v: ids for v, ids in by_value.items() if len(ids) > 1}
    assert not clashes, (
        "these strategies claim IDENTICAL KC1 ratios, which a shared code "
        f"path produces and two distinct rules do not: {clashes}. MAF05's "
        "ruling governs: a strategy tested as something else is not a weak "
        "result, it is not a result. Retract the rows or give each strategy "
        "its own mechanism.")


def test_the_batch_rows_are_all_retracted():
    """The 72 that already happened stay retracted. If a later act revives
    one without giving it its own mechanism, this fails.

    **REPAIRED 2026-08-25 (§46.3), ruled by Hussain. The INTENT is unchanged;
    the MECHANISM was wrong.**

    ~~`if not RETRACTED.search(ids[-1])` — the retraction had to be the LAST
    row in the file.~~ Struck. That asked *"is the retraction the last line?"*
    where the docstring above asks *"has a later act REVIVED one?"*. The two
    were indistinguishable for exactly as long as nothing new was ever
    recorded.

    `post_test.jsonl` is append-only. So the first legitimate new run for a
    batch strategy appends after the retraction, the retraction stops being
    last, and the check reports a revival that did not happen:

        S132-runnable-2026-08-25          <- the collapsed batch run
        S132-runnable-2026-08-25
        S132-BATCH-RETRACTION-2026-08-25  <- retracts the two above
        spec-5a8ac006e33b                 <- a NEW run, its own mechanism

    Nothing is revived there. The fourth row comes from a runner that reads
    each strategy's own Section E specification instead of inferring a family
    — which is the mechanism MAF05's ruling demanded before anything could be
    recorded again.

    **WHAT IT COST WHILE IT STOOD.** 73 strategies carry a batch row, and 75
    specifications are runnable. As written, satisfying the check and
    recording a result were mutually exclusive, permanently — not just for
    this runner and not just today. It embargoed a set of STRATEGIES where the
    ruling retracted a set of RESULTS.

    **WHAT THE REPAIR GIVES UP.** The struck version incidentally guaranteed
    that no batch strategy had ANY post-retraction row — a stronger property
    than this docstring claims or the ruling requires. It arrived as a side
    effect of `[-1]` rather than as a decision. If that property is wanted, it
    needs its own rule and its own name.

    Found by the failure itself, not by review: the repair was ruled
    separately from the build that exposed it, on R3's requirement that a
    check is never changed in the same act as a build.
    """
    revived = []
    for path in sorted(BACKTESTS.glob("*/post_test.jsonl")):
        rows = [json.loads(line) for line in
                path.read_text(encoding="utf-8").splitlines() if line.strip()]
        ids = [r.get("run_id") or "" for r in rows]
        batch = [i for i, x in enumerate(ids) if "-runnable-2026-08-25" in x]
        if not batch:
            continue
        # **EVERY BATCH ROW MUST BE FOLLOWED BY A RETRACTION.** Anchored on
        # the LAST batch row, so appending a fresh batch row after an existing
        # retraction — an actual revival — still fails.
        if not any(RETRACTED.search(x) for x in ids[batch[-1] + 1:]):
            revived.append(path.parent.name)
    assert not revived, (
        f"{revived} carry a `-runnable-2026-08-25` row with no retraction "
        "after it. Those runs collapsed 74 strategies onto 19 results; "
        "reviving one needs its own mechanism first.")


def test_the_repair_still_catches_an_actual_revival(tmp_path):
    """**THE ANTI-VACUITY PROBE FOR THE REPAIR ABOVE** (R-COV-14).

    A repair that made the check stop failing on everything would satisfy the
    suite and protect nothing. This builds the shape the check exists to
    catch — a batch row appended AFTER a retraction — and asserts the repaired
    logic still rejects it, then that it accepts the legitimate shape.

    Operates on fixtures in `tmp_path`, never on `data/backtests/`.
    """
    def verdict(run_ids):
        batch = [i for i, x in enumerate(run_ids)
                 if "-runnable-2026-08-25" in x]
        if not batch:
            return "not a batch strategy"
        return ("clean" if any(RETRACTED.search(x)
                               for x in run_ids[batch[-1] + 1:]) else "REVIVED")

    # The legitimate shape — what the struck version wrongly rejected.
    assert verdict(["S1-runnable-2026-08-25",
                    "S1-BATCH-RETRACTION-2026-08-25",
                    "spec-abc123"]) == "clean"

    # An actual revival — a batch row re-appended after the retraction.
    assert verdict(["S1-runnable-2026-08-25",
                    "S1-BATCH-RETRACTION-2026-08-25",
                    "S1-runnable-2026-08-25"]) == "REVIVED"

    # Never retracted at all.
    assert verdict(["S1-runnable-2026-08-25"]) == "REVIVED"

    # Untouched by the batch, so out of scope either way.
    assert verdict(["spec-abc123"]) == "not a batch strategy"


def test_the_retraction_names_the_defect_not_just_the_fact():
    """A retraction that only says 'invalid' teaches nobody anything. This
    one has to name what went wrong, so the next author reads a diagnosis."""
    sample = None
    for path in sorted(BACKTESTS.glob("*/post_test.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            if "BATCH-RETRACTION" in (row.get("run_id") or ""):
                sample = row
                break
        if sample:
            break
    if sample is None:
        pytest.skip("no batch retraction on disk")
    gaps = sample["stated_gaps"]
    assert "19 DISTINCT" in gaps and "MAF05" in gaps
    assert "not a result" in gaps


def test_a_standing_row_exists_for_the_carefully_run_strategies():
    """The firing control. Without it, a guard that found no standing rows
    at all would pass every check above."""
    rows = standing_rows()
    assert {"S023", "S207", "S076", "S096"} <= set(rows), (
        f"expected the individually-run strategies to have standing rows; "
        f"found {sorted(rows)}")
