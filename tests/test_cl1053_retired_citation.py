"""F38 / CL-1053: the citation gate reads a file deleted on purpose as RETIRED, which every clone carries.

`path_states` answers *"does this citation name a file a clone of the tree can carry?"*. A file deleted at a
recorded commit is in every clone's history (`git show <commit>^:<path>`), so under F45's own criterion (the cited
material is preserved where every reader can reach it) it resolves. Before CL-1053 it read MISSING, and
`tools/verify_citations.py` (CL-1013) refused addendum 1569's first draft for citing the CL-135 dial-seed test by
its path. A name git never knew stays MISSING and refused.
"""
from __future__ import annotations

from adaptive_apex.governance import citation_check as CC

RETIRED = "tests/test_cl135_dial_seed.py"        # deleted by f9f3313c (F38 / CL-724)
TYPO = "tests/test_cl135_dial_sed.py"            # a name git never knew


def _state(tok, text=None):
    states = {ps.token: ps for ps in CC.path_states(text or f"FILES. `{tok}` (deleted).")}
    return states[tok]


def test_plant_a_file_deleted_on_purpose_is_not_refused():
    """Addendum 1569's first draft, read through the real git history: RED before CL-1053 on MISSING."""
    assert CC.unresolvable_paths(f"FILES. `{RETIRED}` (deleted), retired by f9f3313c.") == ()


def test_plant_the_retired_citation_reads_retired_with_the_deleting_commit():
    ps = _state(RETIRED)
    assert ps.state == "RETIRED" and ps.resolves and not ps.refused
    assert ps.rel == RETIRED and ps.candidates and ps.candidates[0].startswith("f9f3313c")


def test_twin_a_name_git_never_knew_is_still_missing_and_refused():
    ps = _state(TYPO)
    assert ps.state == CC.MISSING and ps.refused
    assert CC.unresolvable_paths(f"FILES. `{TYPO}`.") == (TYPO,)


def test_a_bare_basename_of_a_retired_file_is_not_read_as_retired():
    """A slash-less token names a root file or nothing (CL-397); only a full path is looked up in history."""
    ps = _state("test_cl135_dial_seed.py")
    assert ps.state == CC.MISSING and ps.refused


def test_a_file_on_disk_keeps_its_state():
    ps = _state("adaptive_apex/governance/citation_check.py")
    assert ps.state == CC.CODE
