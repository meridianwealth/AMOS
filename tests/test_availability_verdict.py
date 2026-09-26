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
    NO_VERDICT, PERMANENT, PERMANENT_STATUSES, TRANSIENT,
    TRANSIENT_STATUSES, gate_line, read_corpus, status_of, verdict_basis,
    verdict_for,
)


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
    assert counts[NO_VERDICT] * 2 > total, (
        "the corpus is no longer mostly silent — re-read the row before "
        "building the probe on it")
    assert counts[TRANSIENT] == 0, (
        "a transient status has appeared in the record; the gate's basis "
        "changes and G01 should be re-read")
    assert "UNUSABLE AS A BASIS" in verdict_basis(counts)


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
