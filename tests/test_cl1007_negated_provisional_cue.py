"""CL-1007 (F35, session A2; R-CL1007-1 D', PROVISIONAL on Hussain's "ys" 2026-12-05): the sitting reads a raise its
own words call NOT self-resolved as OWED, not PROVISIONAL.

664's "ONE raised for Hussain ... so not self-resolved" and 945's "One raised for Hussain, not self-resolved: CL-416"
matched the bare provisional cue, and the 722/1096 blanket ratifications of provisionals then retired them. The
cue's match is now set aside when a negation in the record's OWN words covers it. His quoted words are his (CL-313),
and a cue word inside a quotation still counts (1508 reports what he was asked).

Plants are RED on 80fde2f9 (before the build); twins are GREEN on both sides. Research:
`research/R-CL1007-1-negated-provisional-cue.md`; gate `scripts/mc_r_cl1007_1_run2.py` (GREEN).
"""
from __future__ import annotations

from adaptive_apex.alerts import rulings as RL


# ------------------------------------------------------------------ PLANTS (RED before the build)
def test_plant_a_raise_its_record_calls_not_self_resolved_is_owed():
    assert RL.ruling_sentence("One raised for Hussain, not self-resolved: PLANT-ZZ-2.") == "OWED"


def test_plant_664s_own_shape_is_owed():
    s = ('ONE raised for Hussain, HALT class 7 under `config/delegation_interval.yaml`, so not self-resolved despite '
         "the session's standing instruction. PLANT-F57-1: score the twin on the trade route.")
    assert RL.ruling_sentence(s) == "OWED"


# ------------------------------------------------------------------ TWINS (GREEN on both sides)
def test_twin_a_negation_inside_his_quotation_does_not_negate():
    assert RL.ruling_sentence('One raised for Hussain: PLANT-ZZ-1 (his note: *"not self-resolved yet"*).') \
        == "PROVISIONAL"


def test_twin_a_self_resolved_provisional_stays_provisional():
    assert RL.ruling_sentence("One raised for Hussain, self-resolved, awaiting his confirm: PLANT-ZZ-4.") \
        == "PROVISIONAL"


def test_twin_a_plain_raise_stays_owed():
    assert RL.ruling_sentence("One raised for Hussain: PLANT-ZZ-3.") == "OWED"


def test_twin_the_compiled_cue_is_unchanged_for_its_other_readers():
    assert RL._LEDGER_PROVISIONAL_CUE.search("not self-resolved") is not None
