"""The git primitives, against this repository's real history.

Not fixtures. The three questions the ordering rule asks are answered against
commits that exist, because a primitive verified only against a fixture is a
primitive verified against its author's idea of git.

The worked case throughout is **E2-3**, whose repair landed in 746be31 and
whose defect was in `_e_no_mechanism`/`_pipeline_eval` rather than in `e2_3`
itself — which is why `symbols` is a tuple.
"""

from __future__ import annotations

import pytest

from adaptive_apex.scenarios.change_ordering import (
    GitUnavailable,
    introducing_commit,
    is_strictly_earlier,
    module_rel_path,
    symbol_landed_commit,
)

E2_3_REPAIR = "746be31"
EARLIER = "617f843"


def test_symbol_landed_commit_finds_the_commit_that_changed_the_builder():
    """`e2_3`'s current form appears first in the repair commit. Fourteen
    earlier commits touch the file and carry a different body, so this is a
    real transition rather than "the first commit that mentions the file"."""
    got = symbol_landed_commit("apex_harness:e2_3")
    assert got is not None, (
        "no commit carries e2_3's current form. If this starts failing with "
        "None, suspect decoding before suspecting history: git's output is "
        "UTF-8 and a codepage decode mangles every em-dash, after which no "
        "blob can hash equal to the working tree.")
    assert got.startswith(E2_3_REPAIR)


def test_a_symbol_that_never_existed_is_refused_rather_than_reported_absent():
    """The distinction that matters: 'no such symbol' is an error, and
    'symbol not yet committed' is PENDING. Collapsing them would let a typo
    read as an uncommitted edit and pass."""
    with pytest.raises(GitUnavailable):
        symbol_landed_commit("apex_harness:no_such_builder_anywhere")


def test_ancestry_holds_in_one_direction_only():
    assert is_strictly_earlier(EARLIER, E2_3_REPAIR)
    assert not is_strictly_earlier(E2_3_REPAIR, EARLIER)


def test_the_same_commit_is_never_strictly_earlier_than_itself():
    """**The negative control that carries the rule.** Every historical repair
    has this shape: the record and the change in one act. If this ever returns
    True the ordering check stops meaning anything, while still passing."""
    assert not is_strictly_earlier(E2_3_REPAIR, E2_3_REPAIR)


def test_a_change_id_that_appears_nowhere_has_no_introducing_commit():
    """`None` here is what makes an entry PENDING rather than satisfied."""
    assert introducing_commit("no-such-change-id-anywhere-in-history") is None


def test_introducing_commit_finds_a_literal_that_is_in_history():
    """The primitive works in the affirmative direction too — otherwise a
    function that always returned None would pass the test above."""
    got = introducing_commit("_e_no_mechanism",
                             rel_path="adaptive_apex/scenarios/apex_harness.py")
    assert got is not None and len(got) == 40


def test_module_rel_path_maps_a_symbol_to_its_file():
    assert module_rel_path("apex_harness:e2_3") == \
        "adaptive_apex/scenarios/apex_harness.py"
    assert module_rel_path("apex_harness_m11:_stale_feed") == \
        "adaptive_apex/scenarios/apex_harness_m11.py"
