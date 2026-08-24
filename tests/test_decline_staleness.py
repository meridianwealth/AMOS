"""The guard that would have caught four stale declines on 2026-08-07.

A scenario decline of the form "Apex exposes no channel for this" is a claim
about the runtime surface. It is true when written and silently stops being
true when the capability arrives. Nothing made anyone look, four times in a day.
"""
import pathlib

import pytest

from adaptive_apex.scenarios.decline_staleness import (
    VERIFIED_ON, VERIFIED_SURFACE, WATCHED, SurfaceDrift, drift, surface)


def test_the_declines_have_been_verified_against_the_current_surface():
    """**This is the control. Read the failure message before changing anything.**

    It fails when a module arrives in `runtime/` or `execution/` after the
    scenario declines were last checked against them. It does not assert any
    particular decline is wrong — it cannot know that. It asserts that nobody
    has looked since the ground moved.

    **The fix is to re-read the declines, not to re-record the fingerprint.**
    Re-recording without re-reading turns this into a formality and restores
    exactly the condition it replaces.
    """
    d = drift()
    assert not d.drifted, d.summary()


def test_a_new_module_is_detected_as_drift():
    """The guard's own negative control — a guard that cannot fire is worse
    than none, because it reads as coverage."""
    d = SurfaceDrift(added=("runtime/regime_declaration.py",), removed=())
    assert d.drifted
    assert "regime_declaration" in d.summary()
    assert "HAS MOVED" in d.summary()


def test_a_removed_module_is_detected_too():
    """Removal invalidates a decline in the other direction: a scenario scored
    against a surface that no longer exists."""
    d = SurfaceDrift(added=(), removed=("runtime/session_calendar.py",))
    assert d.drifted
    assert "GONE" in d.summary()


def test_no_drift_reports_no_drift():
    d = SurfaceDrift(added=(), removed=())
    assert not d.drifted
    assert "unchanged" in d.summary()


def test_the_fingerprint_covers_the_directories_a_capability_can_arrive_in():
    """`scenarios/` is excluded deliberately — it is the harness, and a change
    there is not a change in Apex's capability.

    ~~`assert WATCHED == ("runtime", "execution")`~~

    **`data_vendors` ADDED 2026-08-21, AFTER THE OMISSION COST SOMETHING.**
    An order-book feed — the capability C3-2 and C3-4 decline for — arrived in
    `data_vendors/` that day and this guard did not fire, because the
    directory was not watched. The original pair was not careless: every
    decline this file was built for said "Apex has no X", and Apex's
    capabilities live in `runtime/` and `execution/`. Data ACQUISITION only
    became a category a decline turns on when C3-2 and C3-4 were routed on a
    DATA-SOURCE condition, which is a claim about a vendor surface rather than
    about Apex's own code.

    **`compliance/` and `alpha/` are still excluded, and that is now a
    decision rather than an oversight** — no decline in the register today
    turns on a claim about either. The next one that does should add its
    directory here and say so, as this entry does.
    """
    assert WATCHED == ("runtime", "execution", "data_vendors")
    assert "scenarios" not in WATCHED
    assert all(m.split("/")[0] in WATCHED for m in surface())


def test_the_fingerprint_is_sorted_and_deduplicated():
    """So a diff of this file reads as arrivals and departures, not as churn."""
    assert list(VERIFIED_SURFACE) == sorted(VERIFIED_SURFACE)
    assert len(set(VERIFIED_SURFACE)) == len(VERIFIED_SURFACE)


def test_the_verification_date_is_recorded():
    """A fingerprint with no date cannot be reasoned about — 'verified against
    what, when' is the whole question."""
    assert VERIFIED_ON and len(VERIFIED_ON) == 10 and VERIFIED_ON[4] == "-"


def test_every_recorded_module_still_exists_on_disk():
    """Catches a fingerprint recorded from a stale checkout."""
    package = pathlib.Path(
        __import__("adaptive_apex").__file__).resolve().parent
    missing = [m for m in VERIFIED_SURFACE if not (package / m).is_file()]
    assert not missing, f"recorded but absent: {missing}"
