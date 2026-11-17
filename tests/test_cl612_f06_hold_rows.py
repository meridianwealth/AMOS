"""F118 / CL-612: mc_f06's judged-row check excludes hold-route rows BY NAME, lists them, and stays RED
for any other judged row without F06's cluster keys.

RULED by Hussain, "yes", option (b) (ledger note e0f96f52 under addendum 1256). Hold rows carrying the
keys is the follow-up, CL-738; when it lands, the exclusion is removed.

RED plant: a creation-search judged row without the keys still reads inconsistent and is named.
GREEN twin: the same keyed row beside a hold-route row reads consistent, and the hold row is listed.

*Dated note, 2026-11-17 (F06 / CL-738, session A8):* CL-738 LANDED, so the exclusion these tests pinned is
REMOVED, as the ruling said it would be. Each test below is kept by name and re-pointed, never deleted: an
unkeyed hold row is now RED and named like any other judged row, and a hold registration is counted. The
new behaviour's own plants and twins are `tests/test_cl738_hold_f06_slots.py`.
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "scripts"))

import mc_f06_trial_slots as gate  # noqa: E402

BATCH = {"BG-S-BG-0002": "ONC:BG-S-BG-0002:2/3"}
KEYED = {"batch_id": "BG-S-BG-0002", "clustering_method": "ONC",
         "cluster_id": "ONC:BG-S-BG-0002:2/3", "effective_trials": 4}
HOLD = {"batch_id": "HOLD-FLAT3-USD.CC-1d", "clustering_method": None, "cluster_id": None,
        "effective_trials": 14}


def test_a_search_row_without_the_keys_stays_red_and_is_named():
    unkeyed = dict(KEYED, batch_id="BG-S-BG-0009", clustering_method=None, cluster_id=None)
    v = gate.judged_verdict([KEYED, unkeyed, HOLD], BATCH)
    assert v["judged_consistent"] is False
    # CL-738: ~~["BG-S-BG-0009"]~~ — the unkeyed hold row is no longer excluded, so it is named too.
    assert v["judged_unkeyed"] == ["BG-S-BG-0009", "HOLD-FLAT3-USD.CC-1d"]


def test_a_hold_row_is_excluded_by_name_and_listed_never_silent():
    """CL-738: ~~excluded by name~~. The exclusion is removed: an unkeyed hold row reads RED and named,
    and a hold row carrying F06's keys, equal to its nomination's resolved id, reads consistent."""
    v = gate.judged_verdict([KEYED, HOLD], BATCH)
    assert v["judged_consistent"] is False
    assert v["judged_unkeyed"] == ["HOLD-FLAT3-USD.CC-1d"]
    assert v["hold_rows_excluded"] == [] and v["judged_rows"] == 2
    cid = "NOMINAL:HOLD-FLAT3-USD.CC-1d:1/1"
    keyed_hold = dict(HOLD, clustering_method="NOMINAL", cluster_id=cid)
    v = gate.judged_verdict([KEYED, keyed_hold], dict(BATCH, **{"HOLD-FLAT3-USD.CC-1d": cid}))
    assert v["judged_consistent"] is True


def test_only_hold_rows_is_not_a_pass():
    assert gate.judged_verdict([HOLD], BATCH)["judged_consistent"] is False


def test_a_non_hold_registration_without_a_label_stays_red():
    """RED plant (the follow-on, option (a)): the label count still misses a non-hold registration."""
    v = gate.label_verdict([{"trial_id": "S-BG-0001", "regime_label": "trend|lowvol"},
                            {"trial_id": "S-BG-0009", "regime_label": None},
                            {"trial_id": "HOLD-SCREEN-X", "regime_label": None}])
    # CL-738: ~~label_targets == 2~~ — the unlabelled hold screen is counted now.
    assert v["labelled"] == 1 and v["label_targets"] == 3


def test_a_hold_registration_without_a_label_is_excluded_by_name_and_listed():
    """CL-738: ~~GREEN twin: hold registrations are listed, not counted.~~ They are counted now, and
    nothing is listed as excluded."""
    v = gate.label_verdict([{"trial_id": "S-BG-0001", "regime_label": "trend|lowvol"},
                            {"trial_id": "HOLD-SCREEN-X", "regime_label": None},
                            {"trial_id": "HOLD-FLAT3-USD.CC-1d", "regime_label": None}])
    assert (v["labelled"], v["label_targets"]) == (1, 3)
    assert v["hold_registrations_excluded"] == []
