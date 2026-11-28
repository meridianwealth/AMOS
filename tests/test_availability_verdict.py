r"""M14-32b: read the refusals by status — THE GATE on the probe.

Register row G01. The pin: **"a transient status never yields a permanent
verdict."**

WHAT THE READ FOUND, AND IT DECIDES THE ROW
=============================================
Measured 2026-09-26 over all 28,780 refusal rows in
`data/loop_state/bg_progress.jsonl`:

      24,624   carry NO HTTP status at all — **86%**
      18,191   read exactly "no data: HTTPError" — the class name alone
       4,156   carry HTTP 400
           0   carry 429, 502, 503 or 504

**The probe cannot be justified from this history, and not because the
history says "permanent" — because 86% of it says nothing.**
"""

from __future__ import annotations

import json
import os

import pytest

from adaptive_apex.prospecting.availability_verdict import (
    ENTITLEMENT, NO_VERDICT, PERMANENT, PERMANENT_STATUSES, TRANSIENT,
    TRANSIENT_STATUSES, gate_line, read_corpus, status_of, verdict_basis,
    verdict_for, verdict_of,
)

#: `G29 HC-TRANSIENT-REREAD`, 2026-10-01. The number of transient outcomes at
#: which `G01`'s refusal of the intraday probe must be re-read, because below it
#: there is nothing to calibrate a retry policy against. **30 is the estate's own
#: ruled evidence floor** (`adaptive_apex/testing/evidence_sizing.py` counts
#: trades against a ruled 30), borrowed rather than invented so this threshold is
#: not one more a-priori number. Measured when it was set: 1.
TRANSIENT_CALIBRATION_FLOOR = 30


# --------------------------------------------------------------------------
# THE PIN
# --------------------------------------------------------------------------

@pytest.mark.parametrize("status", TRANSIENT_STATUSES)
def test_a_transient_status_never_yields_a_permanent_verdict(status):
    v = verdict_for(status)
    assert v.kind == TRANSIENT
    assert v.may_blacklist is False
    assert "one-way ratchet" in v.reason


@pytest.mark.parametrize("status", PERMANENT_STATUSES)
def test_a_permanent_status_does_yield_one(status):
    """The positive control. A gate that refuses everything is not a
    gate, and every refusal above would pass against one."""
    v = verdict_for(status)
    assert v.kind == PERMANENT and v.may_blacklist is True


def test_silence_is_not_permanence():
    """**The whole gate is this one refusal.**

    A probe treating an absent status as permanent would blacklist on the
    strength of a discarded reason — 86% of the corpus.
    """
    v = verdict_for(None)
    assert v.kind == NO_VERDICT and v.may_blacklist is False
    assert "Silence is NOT permanence" in v.reason


def test_an_unclassified_status_yields_no_verdict():
    """Adding a status to a set is a decision with a reason, never a
    default. 418 is a real Binance status and is in neither set."""
    v = verdict_for(418)
    assert v.kind == NO_VERDICT
    assert "neither declared set" in v.reason


def test_the_two_sets_do_not_overlap():
    assert not set(PERMANENT_STATUSES) & set(TRANSIENT_STATUSES)


# --------------------------------------------------------------------------
# READING THE REAL CORPUS
# --------------------------------------------------------------------------

def test_the_status_is_recovered_from_the_message_where_there_is_one():
    assert status_of("no data: HTTPError: HTTP Error 400: Bad Request") == 400
    assert status_of("no data: HTTPError") is None
    assert status_of("vendor-blocked: EODHD served no 1h bar") is None


def test_the_live_corpus_is_mostly_silent_and_the_basis_says_so():
    """**The measurement the row turns on, asserted against the file.**"""
    path = "data/loop_state/bg_progress.jsonl"
    if not os.path.exists(path):
        pytest.skip("no progress ledger in this environment")
    outcomes = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            row = json.loads(line)
            outcome = str(row.get("outcome", ""))
            if outcome.startswith(("no data", "vendor-blocked")):
                outcomes.append(outcome)
    counts = read_corpus(outcomes)
    total = sum(counts.values())
    assert total > 20000, total
    # ~~assert counts[NO_VERDICT] * 2 > total ("the corpus is no longer
    # mostly silent — re-read the row before building the probe on it")~~
    # **RE-READ 2026-10-19, F74 / CL-320 (R-F74-3).** It fired, which is the
    # check working, and the re-read it demanded was carried out:
    #
    #       refusal outcomes  107,623   (44,277 at G29)
    #       PERMANENT          60,274   HTTP 400
    #       ENTITLEMENT         7,753   HTTP 404 refused by the PLAN, which this
    #                                   reader could not see until today
    #       TRANSIENT               6   4 urllib 500s + one 502 and one 500 in
    #                                   the entitlement writer's spelling
    #       NO_VERDICT         39,590   = 36.8%, from 65% at G29
    #       429s observed           0   <- the hazard G01 actually named
    #
    # **G01's refusal of G24 CP-PROBE STANDS on its decision ground** — six
    # transients cannot calibrate a retry policy and no 429 has ever been
    # observed — while its stated BASIS ("mostly silent") is now false: most
    # rows carry a status. Asserting silence again would assert a fact that
    # has changed; the assertion moves to the two things the refusal turns
    # on, the transient floor below and the 429 count here.
    assert sum(1 for o in outcomes if status_of(o) == 429) == 0, (
        "a 429 now exists in the refusal corpus — the rate limit G01's own "
        "reasoning named ('never targeted again' from a 429 would delete good "
        "instruments). Re-read G01 and G24 before any probe is built")
    # ~~No transient status may appear at all.~~ **RE-EXPRESSED 2026-10-01,
    # `G29 HC-TRANSIENT-REREAD` (addendum 467).** One appeared — a single
    # `HTTP Error 500` — and this line fired, which is the check working. The
    # re-read it demanded was carried out and **`G01`'s refusal STANDS**:
    #
    #       refusal outcomes   44,277   (28,780 when G01 refused)
    #       PERMANENT          15,392
    #       TRANSIENT               1   = 0.002%, not a population
    #       NO_VERDICT         28,884   = 65%, improved from 86%
    #       429s observed           0   <- the hazard G01 actually named
    #
    # `G01` refused `G24 CP-PROBE` because *"86% carry no status and ZERO are
    # transient"*, its stated worry being that *"'never targeted again' from a
    # 429 would have deleted 287 good instruments"*. **There are still no
    # 429s**, so that risk is unobserved rather than retired, and one HTTP 500
    # cannot calibrate a retry policy.
    #
    # Asserting zero again would be asserting a fact that has changed. The
    # threshold moves to where the DECISION is: enough transients to calibrate
    # against. `TRANSIENT_CALIBRATION_FLOOR` is the estate's own ruled
    # 30-observation floor, borrowed deliberately rather than invented.
    assert counts[TRANSIENT] < TRANSIENT_CALIBRATION_FLOOR, (
        f"{counts[TRANSIENT]} transient outcomes now exist, at or above the "
        f"{TRANSIENT_CALIBRATION_FLOOR} needed to calibrate a retry policy. "
        "`G01`'s refusal of `G24 CP-PROBE` rested on there being none to learn "
        "from; that ground is gone and the refusal must be re-read again — "
        "check whether any are 429s, which is the case its own reasoning named")
    # ~~assert "UNUSABLE AS A BASIS" in verdict_basis(counts)~~ — false since
    # the corpus stopped being mostly silent (re-read above, 2026-10-19); the
    # basis line must instead STATE the transient count it rests on.
    assert f"{counts[TRANSIENT]} transient" in verdict_basis(counts)


def test_zero_transient_is_reported_as_unobserved_not_as_absence():
    """**The distinction that keeps this honest.**

    The silent rows could contain every rate limit the estate ever
    received. Reporting "no throttling happened" from a record that
    mostly records nothing is a claim the data cannot support — the same
    shape as CP-SURV-1's zero departures.
    """
    counts = read_corpus(["no data: HTTPError"] * 90
                         + ["no data: HTTP Error 400: Bad"] * 10)
    basis = verdict_basis(counts)
    assert "UNOBSERVED" in basis
    assert "never 'throttling did not happen'" in basis


def test_a_corpus_that_mostly_speaks_is_usable():
    """The other branch — without it the UNUSABLE verdict is untested and
    a function that always said UNUSABLE would pass every check above."""
    counts = read_corpus(["no data: HTTP Error 400: Bad"] * 90
                         + ["no data: HTTPError"] * 10)
    basis = verdict_basis(counts)
    assert basis.startswith("usable")
    assert "90 permanent" in basis


def test_an_empty_corpus_says_so():
    assert verdict_basis(read_corpus([])) == "no refusals read"


def test_the_gate_line_states_the_counts_and_the_basis():
    line = gate_line(read_corpus(["no data: HTTPError"] * 3
                                 + ["no data: HTTP Error 400: x"]))
    assert "NO_VERDICT 3" in line and "PERMANENT 1" in line
    assert "UNUSABLE AS A BASIS" in line


# --------------------------------------------------------------------------
# F74 / CL-320 (R-F74-3): both writers' spellings, and the plan's refusal
# --------------------------------------------------------------------------

_ENT = ("vendor-blocked: ISDW.L: EODHD intraday 1h refused with HTTP {} — the "
        "plan's entitlement, not the data")


def test_the_entitlement_writers_status_is_read_not_silent():
    assert status_of(_ENT.format(404)) == 404
    assert status_of("no data: HTTPError: HTTP Error 404: Not Found") == 404


def test_a_plan_refusal_never_blacklists_an_instrument():
    v = verdict_of(_ENT.format(404))
    assert v.kind == ENTITLEMENT and not v.may_blacklist


def test_a_5xx_in_the_entitlement_spelling_is_still_transient():
    """THE PLANT the old reader missed: two of these were invisible to G01."""
    for code in (500, 502):
        assert verdict_of(_ENT.format(code)).kind == TRANSIENT


def test_urllib_spelling_and_a_bare_class_name_are_unchanged():
    assert verdict_of("no data: HTTPError: HTTP Error 400: Bad Request").kind == PERMANENT
    assert verdict_of("no data: HTTPError").kind == NO_VERDICT
    assert verdict_of("vendor-blocked: X.FOREX: EODHD served no 1h bars since "
                      "2020-10-01").kind == NO_VERDICT
