r"""HC-39c: a deferral is a dated row in Hussain's own words, or it is nothing.

Register row C03. The pin: **"an undeferred finding's rung rises with
persistence; a deferred one holds; a deferral with no verbatim text is
REFUSED."** All three are below.

**SILENCE MUST ESCALATE.** That is why nothing here infers a deferral — a
finding nobody has looked at and a finding consciously parked must not be
the same state, and the only thing that can tell them apart is a record
someone wrote.
"""

from __future__ import annotations

import pytest

from adaptive_apex.health.deferral import (
    DEFERRAL_STATES, Deferral, DeferralMalformed, DeferralStore,
    MIN_VERBATIM_CHARS, climb_is_held, deferral_state,
)

WORDS = "park this until the gateway login lands"


def _store(tmp_path) -> DeferralStore:
    return DeferralStore(root=str(tmp_path))


def _deferral(**kw) -> Deferral:
    base = dict(finding_id="F-CAP-fact:x", deferred_on="2026-09-20",
                verbatim=WORDS, deferred_by="Hussain")
    base.update(kw)
    return Deferral(**base)


# --------------------------------------------------------------------------
# THE PIN, CLAUSE 3 — refusal comes first because it is the load-bearing one
# --------------------------------------------------------------------------

def test_a_deferral_with_no_verbatim_text_is_refused():
    """The standing rule: ratification requires the verbatim formulation.

    A flag records that someone clicked something. The words record what
    was decided, and those are different facts.
    """
    with pytest.raises(DeferralMalformed) as exc:
        _deferral(verbatim="")
    assert "verbatim" in str(exc.value)


def test_a_gesture_is_not_a_quote():
    """A two-character "quote" is a flag wearing a string's clothes.

    Twelve characters, CHOSEN A PRIORI and recorded as such — this control
    is what would move it.
    """
    with pytest.raises(DeferralMalformed):
        _deferral(verbatim="ok")
    assert len("ok") < MIN_VERBATIM_CHARS


def test_an_undated_deferral_is_refused():
    """An undated deferral cannot expire and cannot be audited."""
    for bad in ("", "soon", "2026-9-20", "20 September"):
        with pytest.raises(DeferralMalformed):
            _deferral(deferred_on=bad)


def test_a_deferral_must_name_who_made_it():
    with pytest.raises(DeferralMalformed):
        _deferral(deferred_by="  ")


def test_a_deferral_cannot_expire_before_it_was_made():
    with pytest.raises(DeferralMalformed):
        _deferral(deferred_on="2026-09-20", expires_on="2026-09-01")


def test_a_well_formed_deferral_is_accepted():
    """The positive control. Without it every refusal above is vacuous —
    a constructor that rejected everything would pass all five."""
    d = _deferral(expires_on="2026-09-30")
    assert d.verbatim == WORDS and d.expires_on == "2026-09-30"


# --------------------------------------------------------------------------
# THE PIN, CLAUSES 1 AND 2 — held, and resumed
# --------------------------------------------------------------------------

def test_an_undeferred_finding_is_not_held(tmp_path):
    """Silence escalates. Nothing is inferred from the absence of a row."""
    store = _store(tmp_path)
    assert deferral_state(store, "F-CAP-anything", "2026-09-25") == "NONE"
    assert climb_is_held(store, "F-CAP-anything", "2026-09-25") is False


def test_a_deferred_finding_holds(tmp_path):
    store = _store(tmp_path)
    store.append(_deferral())
    assert deferral_state(store, "F-CAP-fact:x", "2026-09-25") == "HELD"
    assert climb_is_held(store, "F-CAP-fact:x", "2026-09-25") is True


def test_a_deferral_with_no_expiry_holds_indefinitely(tmp_path):
    """"Park this forever" is a real decision, not an oversight."""
    store = _store(tmp_path)
    store.append(_deferral(expires_on=None))
    assert climb_is_held(store, "F-CAP-fact:x", "2099-01-01") is True


def test_an_expired_deferral_stops_holding(tmp_path):
    store = _store(tmp_path)
    store.append(_deferral(expires_on="2026-09-22"))
    assert deferral_state(store, "F-CAP-fact:x", "2026-09-21") == "HELD"
    assert deferral_state(store, "F-CAP-fact:x", "2026-09-25") == "EXPIRED"
    assert climb_is_held(store, "F-CAP-fact:x", "2026-09-25") is False


def test_expired_is_a_distinct_state_from_never_deferred(tmp_path):
    """Both resume the climb, and they are not the same fact.

    One says the operator looked and the window ran out. Collapsing them
    would lose that a decision was ever made.
    """
    store = _store(tmp_path)
    store.append(_deferral(expires_on="2026-09-22"))
    assert deferral_state(store, "F-CAP-fact:x", "2026-09-25") == "EXPIRED"
    assert deferral_state(store, "F-CAP-other", "2026-09-25") == "NONE"
    assert set(DEFERRAL_STATES) == {"NONE", "HELD", "EXPIRED"}


def test_the_climb_resumes_from_where_it_paused_not_from_zero(tmp_path):
    """The spec says so in as many words, and the reason is laundering.

    A finding deferred at nine run days is still one that has stood nine
    days. Resetting would make an operator-parked finding permanently
    YOUNGER than one nobody looked at — rewarding the parking.

    Nothing in this module touches a count: `climb_is_held` answers a
    question and `finding_persistence` keeps counting regardless, so the
    count a resumed finding carries is the one it earned.
    """
    store = _store(tmp_path)
    store.append(_deferral(expires_on="2026-09-22",
                           persistence_at_deferral=9))
    row = store.newest_for("F-CAP-fact:x")
    assert row.persistence_at_deferral == 9
    assert climb_is_held(store, "F-CAP-fact:x", "2026-09-25") is False
    import inspect
    from adaptive_apex.health import deferral as mod
    assert "persistence=0" not in inspect.getsource(mod)


# --------------------------------------------------------------------------
# THE RECORD
# --------------------------------------------------------------------------

def test_the_store_is_append_only_and_the_newest_row_governs(tmp_path):
    """A finding can be deferred, expire, and be deferred again. The
    earlier rows are its history, not mistakes to be overwritten."""
    store = _store(tmp_path)
    store.append(_deferral(expires_on="2026-09-22"))
    store.append(_deferral(deferred_on="2026-09-24",
                           verbatim="park it again, same reason"))
    assert len(store.all()) == 2
    assert store.newest_for("F-CAP-fact:x").deferred_on == "2026-09-24"
    assert climb_is_held(store, "F-CAP-fact:x", "2026-09-25") is True


def test_no_wall_clock_is_read_in_the_decision_path():
    """`CLAUDE.md`'s determinism rule, asserted rather than trusted.

    Expiry is evaluated against a date threaded in. A module that called
    `date.today()` would give a different verdict on a replay of the same
    run, which is the whole hazard.
    """
    import inspect
    from adaptive_apex.health import deferral as mod
    src = inspect.getsource(mod)
    for banned in ("date.today", "datetime.now", "time.time"):
        assert banned not in src, f"{banned} in a decision path"


def test_a_round_trip_survives_the_file(tmp_path):
    store = _store(tmp_path)
    store.append(_deferral(expires_on="2026-09-30",
                           persistence_at_deferral=4))
    back = _store(tmp_path).newest_for("F-CAP-fact:x")
    assert back.verbatim == WORDS
    assert back.persistence_at_deferral == 4
