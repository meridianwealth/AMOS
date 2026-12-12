"""CL-1451 (F35, session A2; PROVISIONAL R-CL1451-1 A'; `research/R-CL1451-1-c3-pinned-ledger.md`).

R-CL1007-1's two step-4 gates read the ledger at their own pre-registration commit, never the live file, and a
commit git cannot serve is a harness error (exit 70). Cheap: no gate is run here; `scripts/mc_r_cl1451_1_pinned.py`
runs them.
"""
from __future__ import annotations

import importlib

import pytest

GATES = {"scripts.mc_r_cl1007_1_cue_and_dispositions": "c6cbfdb1", "scripts.mc_r_cl1007_1_run2": "e29a4e73"}


@pytest.mark.parametrize("mod", sorted(GATES))
def test_plant_each_gate_reads_the_ledger_at_its_preregistration(mod):
    g = importlib.import_module(mod)
    assert g.PINNED_AT == GATES[mod]
    text = g.pinned_ledger()
    assert "## Addendum 1645" not in text and "## Addendum 1646" not in text     # before the build it confirmed


@pytest.mark.parametrize("mod", sorted(GATES))
def test_twin_an_unservable_commit_is_a_harness_error(mod, monkeypatch):
    g = importlib.import_module(mod)
    monkeypatch.setattr(g, "PINNED_AT", "0" * 40)
    with pytest.raises(SystemExit) as e:
        g.pinned_ledger()
    assert e.value.code == 70
