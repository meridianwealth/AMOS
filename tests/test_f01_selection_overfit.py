"""F01 — the four selection-overfit validators, wired SHADOW onto the judge.

Each test names the way the wiring could be WRONG while a field-existence
check stayed green. The gate is `scripts/mc_f01_selection_overfit.py` (7
invariants, 6 of 6 plants RED, 1 of 1 twin quiet, two runs identical); these
are the suite-side pins.

**TWO OF THESE PIN A DEFECT RATHER THAN A FIX**, deliberately and with the
reason written in: `stochastic_dominance` is the sign of
`performance_degradation`, and `pbo.py`'s header figure disagreed with the
paper it quotes. Pinning the first means a later correction has to be a
deliberate act with its own ruling; correcting the second here would have been
a silent change to a primary-source quote.
"""
from __future__ import annotations

import itertools
import math
import random
import re

import pytest

from adaptive_apex.research import pbo as pbo_mod
from adaptive_apex.research import selection_overfit as so
from adaptive_apex.research import walk_forward as wf

SEED = 20261008


def _matrix(trials=6, n=640, seed=SEED):
    rng = random.Random(seed)
    return [[rng.gauss(0.0003, 0.01) for _ in range(n)]
            for _ in range(trials)]


def _signal(n=640, seed=SEED + 1):
    rng = random.Random(seed)
    p, out = 0, []
    for _ in range(n):
        if rng.random() < 0.05:
            p = 1 - p
        out.append(float(p))
    return out


def _assembled(**over):
    m = _matrix()
    kw = dict(trial_returns=m, positions=_signal(),
              asset_returns=m[0], development=m[0], max_hold_bars=20,
              median_hold_bars=12, seed=SEED, prior_judgements=3,
              permutations=150)
    kw.update(over)
    return so.assemble(**kw)


# --------------------------------------------------------------- it is shadow
def test_the_block_gates_nothing_and_gates_is_not_a_parameter():
    """R-CL-23 rules PBO *"recorded, not gated"*; addendum 620 rules the
    per-fold signs recorded and NOT a door. `gates` is therefore a literal
    with `init=False`, not a flag a caller could pass — a shadow that can be
    switched on by an argument is one argument away from an unruled door."""
    r = _assembled()
    assert r.gates is False
    with pytest.raises(TypeError):
        so.SelectionOverfit(pbo={}, timing={}, folds={}, holdout={},
                            gates=True)                     # type: ignore[call-arg]


def test_the_emitted_record_carries_no_verdict_shaped_key():
    rec = _assembled().as_record()
    for key in ("pass", "passed", "fail", "failed", "verdict", "final",
                "door", "state"):
        assert key not in rec, f"{key!r} would read as a verdict"
    assert rec["gates"] is False
    assert "recorded, never gating" in rec["shadow_note"]


def test_final_in_the_judge_does_not_read_the_shadow_block():
    """**THE STATIC HALF, and it is the one that holds against a later
    session.** A runtime assertion that `final` did not move proves it for one
    world. This reads the call site's own `final = ...` line and fails if the
    shadow record is ever conjoined to it."""
    from pathlib import Path
    src = (Path(__file__).resolve().parents[1] / "scripts"
           / "loop_background.py").read_text(encoding="utf-8")
    i = src.index("def judge_survivor(")
    body = src[i:src.index("\ndef ", i + 10)]
    line = next(l.strip() for l in body.splitlines()
                if re.match(r"\s*final\s*=", l))
    for token in ("_sel", "selection_overfit", "pbo", "timing", "folds",
                  "holdout", "so."):
        assert token not in line, (
            f"the judge's `final` line mentions {token!r}: {line}. R-CL-23 "
            "and addendum 620 rule these RECORDED; a verdict that reads them "
            "is an unruled door.")
    assert '"selection_overfit"' in body, (
        "the shadow block is no longer on the judged row at all")


# ------------------------------------------------------------- the fast path
def test_the_fast_path_is_the_same_sharpe_union_by_union():
    """The fast path's claim is about `pbo.sharpe`, so it is checked there.
    Checking it only through PBO's logits tests a RANK statistic, which cannot
    see a per-split scale error — the gate's own I5 ran GREEN on a broken
    fast path for exactly that reason before it was rewritten."""
    trials = _matrix(trials=4, n=256)
    groups = 8
    size = len(trials[0]) // groups
    blocks = [list(range(i * size, (i + 1) * size)) for i in range(groups)]
    moments = [pbo_mod._block_moments(t, blocks) for t in trials]
    worst = 0.0
    for ids in itertools.combinations(range(groups), groups // 2):
        flat = [i for g in ids for i in blocks[g]]
        for t, m in zip(trials, moments):
            worst = max(worst, abs(pbo_mod.sharpe([t[i] for i in flat])
                                   - pbo_mod._sharpe_from_moments(m, ids)))
    assert worst < 1e-9, f"block-moment Sharpe is off by {worst:.3e}"


def test_the_fast_path_gives_the_same_pbo_and_the_same_logits():
    trials = _matrix(trials=5, n=320)
    slow = pbo_mod.compute(trials, groups=8)
    fast = pbo_mod.compute(trials, groups=8, fast=True)
    assert slow.pbo == fast.pbo
    assert max(abs(a - b) for a, b in zip(slow.logits, fast.logits)) < 1e-9
    assert slow.dominance_fraction == fast.dominance_fraction


def test_fast_with_a_supplied_scorer_is_refused_not_ignored():
    """A caller who supplied Omega and silently got Sharpe would be reading
    the wrong statistic with no way to tell."""
    with pytest.raises(pbo_mod.PBOMisuse, match="DEFAULT Sharpe"):
        pbo_mod.compute(_matrix(trials=3, n=128), groups=8, fast=True,
                        performance=pbo_mod.sharpe)


def test_s16_forms_twelve_thousand_eight_hundred_and_seventy_splits():
    """The paper says 12,780 twice and `pbo.py` repeated it; C(16,8) is
    12,870. Pinned so the figure cannot drift back to the quoted one."""
    assert math.comb(16, 8) == 12870
    r = pbo_mod.compute(_matrix(trials=3, n=320), groups=16, fast=True)
    assert r.splits == 12870


# ------------------------------------------------------- the trial dimension
def test_a_small_grid_is_warned_about_and_a_large_one_is_not():
    """Two-way. `LOW_SPLIT_WARNING` guards the dimension that cannot be small
    at S=16; the dimension that IS small here is the TRIAL count — the
    creation grids hold 3 to 18 variants."""
    few = pbo_mod.compute(_matrix(trials=4, n=320), groups=8, fast=True)
    assert any("ONLY 4 TRIALS" in n for n in few.notes)
    many = pbo_mod.compute(_matrix(trials=12, n=320), groups=8, fast=True)
    assert not any("TRIALS" in n for n in many.notes)


def test_pbo_sees_the_whole_selection_not_the_pool_without_it():
    """The judge's `pool_rets` excludes the candidate because the SPA needs it
    excluded. A caller passing that through measures a different selection and
    the number looks the same."""
    full = _matrix(trials=6, n=320)
    assert so.pbo_block(full)["trials"] == 6
    assert so.pbo_block(full[1:])["trials"] == 5


def test_one_trial_is_refused_rather_than_answered():
    b = so.pbo_block([[0.01] * 320])
    assert b["state"] == "REFUSED"
    assert "SELECTION" in b["reason"]


# -------------------------------------------------- the dominance mislabel
def test_stochastic_dominance_is_the_sign_of_degradation_and_this_is_pinned():
    """*Dated note, 2026-11-18 (CL-775): the correction this test was written
    to announce HAS HAPPENED. The field is retired and its name reserved in
    `pbo.RETIRED_FIELDS`; the test now pins the retirement: the pinned
    identity holds for the RESERVED reading of a stored value (what the 1,138
    stored blocks say), and no live result carries the name. The text below
    is the test as it stood before, kept.*

    **THIS PINS A DEFECT, DELIBERATELY.** The paper defines stochastic
    dominance over DISTRIBUTIONS (*"whether the distribution of Rn* across all
    c∈CS stochastically dominates over the distribution of all R"*);
    `pbo.py` compares two medians, so the field is algebraically the sign of
    `performance_degradation` and two of the four statistics are one.
    Measured identical in 200 of 200 random trial sets
    (`scripts/measure_f01_validators.py`, M4).

    It is pinned rather than fixed because
    `tests/test_backtest_measures.py::test_a_clean_sweep_is_not_flagged_as_
    overfit` asserts the shipped field and R3 forbids moving a check to suit a
    build. `dominance_fraction` is the second reading added beside it; the
    correction to the first is its own act, and this test failing is how a
    later session learns it happened."""
    rng = random.Random(SEED)
    for _ in range(25):
        n_t = rng.randint(2, 10)
        trials = [[rng.gauss(0, 0.01) for _ in range(128)]
                  for _ in range(n_t)]
        r = pbo_mod.compute(trials, groups=8, fast=True)
        assert not hasattr(r, "stochastic_dominance")
        stored = {"stochastic_dominance": r.performance_degradation > 0,
                  "performance_degradation": r.performance_degradation}
        assert pbo_mod.retired_reading(stored, "stochastic_dominance")["agrees"] is True


def test_dominance_fraction_is_a_real_second_reading():
    r = pbo_mod.compute(_matrix(trials=6, n=320), groups=8, fast=True)
    assert 0.0 <= r.dominance_fraction <= 1.0
    assert "beats the split median" in r.summary()


# ------------------------------------------------------------------ the folds
def test_a_refused_fold_block_carries_no_number():
    """R4 clause (c) in module form: a declared gap bounds the ABSENCE of a
    measurement and never the value of one. A refusal carrying `signs: []` and
    `positive_folds: 0` reads as a measurement of zero."""
    b = so.fold_block([0.001] * 40, max_hold_bars=5)
    assert b["state"] == "REFUSED" and b["reason"]
    for numeric in ("signs", "positive_folds", "scored_folds",
                    "return_per_maxdd", "embargo", "purge"):
        assert numeric not in b, f"the refusal carries {numeric!r}"


def test_a_measured_fold_block_carries_all_five_reproducibility_facts():
    """*"A fold structure reported as '5-fold walk-forward' is not
    reproducible and this estate has been bitten by unreproducible claims
    before"* — `walk_forward.py`'s own words."""
    b = so.fold_block(_matrix(trials=1, n=900)[0], max_hold_bars=20,
                      median_hold_bars=11)
    assert b["state"] == "MEASURED"
    for fact in ("steps", "anchored", "train_window", "test_window", "purge",
                 "embargo"):
        assert fact in b
    assert len(b["signs"]) == b["steps"] == so.FOLD_STEPS
    assert b["scored_folds"] == sum(1 for s in b["signs"] if s is not None)
    assert b["positive_folds"] == sum(1 for s in b["signs"] if s == 1)


def test_the_embargo_is_the_ruled_figure_and_a_missing_one_refuses():
    """R-CL-17: *"an embargo of one maximum holding period separates adjacent
    windows."* `run_specifications.walk_forward_score` hardcodes 5; a literal
    in place of the ruled figure is the shape of CL-25's defect."""
    dev = _matrix(trials=1, n=900)[0]
    ok = so.fold_block(dev, max_hold_bars=37, median_hold_bars=20)
    assert ok["purge"] == ok["embargo"] == 37
    # the field is rounded to four places deliberately — it is a share for a
    # reader, not a ratio for arithmetic
    assert ok["embargo_share_of_test_window"] == round(
        37 / ok["test_window"], 4)
    assert so.fold_block(dev, max_hold_bars=None)["state"] == "REFUSED"
    assert so.fold_block(dev, max_hold_bars=0)["state"] == "REFUSED"


def test_the_median_holding_period_travels_beside_the_ruled_maximum():
    """Two owners disagree — R-CL-17 says MAXIMUM, the judge's own g1 lag door
    is handed `median(episodes)` — and the gap is an order of magnitude on a
    trend rule (386 rows against a 6,755-row development window on AMD.US /
    `ma_cross`, measured 2026-10-08). The contradiction is the finding (R4
    clause a); both figures ride so a re-ruling needs no re-run."""
    b = so.fold_block(_matrix(trials=1, n=900)[0], max_hold_bars=40,
                      median_hold_bars=9)
    assert b["median_hold_bars"] == 9
    assert b["embargo"] == 40


def test_the_fold_count_matches_the_library_backtests():
    """A different fold count would make the judge's per-fold record
    incomparable with `run_specifications.walk_forward_score`'s, which is the
    one thing addendum 620's ruling asks the record to be good for."""
    assert so.FOLD_STEPS == 5
    assert so.MIN_FOLD_DEVELOPMENT == wf.MIN_FOLD_ROWS * so.FOLD_STEPS


# -------------------------------------------------------- the holdout re-reads
def test_an_unsupplied_holdout_count_is_refused_and_a_zero_is_a_first_look():
    """Measured 2026-10-08: 897 of 3,199 distinct cells have been judged on
    more than one `run_on`, up to 19 times, while every judged row carries
    *"background sweep; holdout read once, here"*. Unknown and zero are
    different facts and collapsing them is how that note survived."""
    unknown = so.holdout_reads(None)
    assert unknown["state"] == "REFUSED"
    assert "not zero" in unknown["reason"]
    assert "prior_judgements_of_this_cell" not in unknown

    first = so.holdout_reads(0)
    assert first["state"] == "MEASURED"
    assert first["reads_of_this_holdout"] == 1
    assert first["row_note_holdout_read_once_is_true"] is True

    later = so.holdout_reads(18)
    assert later["reads_of_this_holdout"] == 19
    assert later["row_note_holdout_read_once_is_true"] is False


# ----------------------------------------------------------------- the timing
def test_the_timing_block_carries_its_null_as_a_stated_limit():
    """The null is a block BOOTSTRAP, so exposure is held in expectation only
    (sd 0.063 at a realised 0.50). A true permutation was built and REFUTED on
    size and power, so the code did not change — the limit rides with the
    number instead."""
    b = so.timing_block(_signal(), _matrix(trials=1, n=640)[0], seed=SEED,
                        permutations=120)
    assert b["state"] == "MEASURED"
    assert 0.0 < b["p_value"] <= 1.0
    assert "expectation, not exactly" in b["null"]


def test_a_short_series_refuses_the_timing_test():
    b = so.timing_block([1.0] * 50, [0.01] * 50, seed=SEED)
    assert b["state"] == "REFUSED"
    assert "p_value" not in b


# ----------------------------------------------------------------- assembly
def test_assemble_reports_which_readings_answered():
    """A report that called a refusal a measurement is the failure mode the
    whole block exists against."""
    full = _assembled()
    assert set(full.measured()) == {"pbo", "timing", "folds", "holdout"}
    partial = _assembled(development=[0.001] * 40, prior_judgements=None)
    assert "folds" not in partial.measured()
    assert "holdout" not in partial.measured()
    assert "pbo" in partial.measured()
    rec = partial.as_record()
    assert rec["folds"]["state"] == "REFUSED"
    assert rec["holdout"]["state"] == "REFUSED"


def test_the_whole_record_serialises():
    """It goes on an append-only jsonl row; a value json cannot write would
    take the judge down after the verdict."""
    import json
    json.dumps(_assembled().as_record())


# ------------------------------------------- CL-140 (a), addendum 642's clause
def test_the_judged_rows_holdout_note_reports_the_real_read_count():
    """**RULED: CL-140 (a), ledger addendum 642** (Hussain, 2026-10-08,
    "adopt") — *"every judged row's holdout note reports the cell's real read
    count."*

    ~~`"background sweep; holdout read once, here"`~~ was written on EVERY
    read and was false for **899 of 3,199 cells** by 642's own measurement,
    max 19 reads, with 14 of the 23 final-pass rows coming from re-read cells.

    Four branches, and the fourth is the one the old string got wrong:
    a first read says so; a later read gives the number; an UNSUPPLIED count
    says UNKNOWN rather than falling back to "once"; and a block that RAISED
    is treated as unknown too. **No branch may say "read once".**
    """
    import scripts.loop_background as lb

    first = lb.holdout_note_for({"holdout": so.holdout_reads(0)})
    assert "FIRST holdout read" in first and "verdict of record" in first

    later = lb.holdout_note_for({"holdout": so.holdout_reads(18)})
    assert "read 19 of this cell's holdout" in later
    assert "18 earlier read(s)" in later
    # the ruling's two other clauses ride on the row rather than being implied
    assert "cannot turn a fail into a pass" in later
    assert "NOT added to effective_trials" in later

    for absent in ({"holdout": so.holdout_reads(None)}, {"state": "RAISED"},
                   None, {}):
        note = lb.holdout_note_for(absent)
        assert "UNKNOWN" in note, note
        assert "unknown is not one" in note, note

    # the struck string may not come back by any route
    for case in ({"holdout": so.holdout_reads(0)},
                 {"holdout": so.holdout_reads(18)},
                 {"holdout": so.holdout_reads(None)},
                 {"state": "RAISED"}, None, {}):
        assert "read once" not in lb.holdout_note_for(case)


def test_the_note_is_a_record_and_changes_no_verdict():
    """642 rules two further clauses — a later read may never turn a fail into
    a pass, and 643 rules that a PASSED cell is not re-judged at all — and
    **neither is built here.** What this pins is that the note is a RECORD: a
    string, on every branch, never a verdict.

    ~~The first version scanned the function's source for the tokens "final",
    "verdict", "return True"...~~ — struck: the note's own prose SAYS "verdict
    of record", so the scan failed on the text it was meant to protect. It was
    testing for substrings in a string literal, not for control flow, and it
    would have passed just as happily on a helper that returned a bool while
    avoiding those words. The invariant that means something is the TYPE.

    The static guarantee that `final` cannot read any of this lives in
    `test_final_in_the_judge_does_not_read_the_shadow_block`, which reads the
    judge's own `final = ...` line; it is not restated here.
    """
    import scripts.loop_background as lb

    for case in ({"holdout": so.holdout_reads(0)},
                 {"holdout": so.holdout_reads(18)},
                 {"holdout": so.holdout_reads(None)},
                 {"state": "RAISED"}, None, {}, {"holdout": {}}):
        note = lb.holdout_note_for(case)
        assert isinstance(note, str) and note, repr(note)
        assert not isinstance(note, bool)
        # it always says what it is, so no reader takes it for a verdict
        assert note.startswith("background sweep;"), note
