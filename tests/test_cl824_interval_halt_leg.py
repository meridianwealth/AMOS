"""CL-824 (F20, I52 HC-GOV-INTERVAL): the interval receipt reads X24's RATIFIED file — the HALT list and the
sitting cap K — through the estate's one reader, instead of printing "unratified" six weeks after it was
ratified (addendum 602). The HALT-class leg names the waiting provisionals that hit a never-graduate class,
read on the FULL RULINGS paragraph, and does NOT change the outcome (provisional R-CL824-1: a keyword reader
measured 4-7 false of 9 hand-read cannot grade; research/R-CL824-halt-leg.md).

Plants are RED on the tree before the build (no `interval_facts`; the detail says "unratified"); the twins
hold the outcome rule as it was."""
from __future__ import annotations

import os

import pytest

from adaptive_apex.health import governance_interval as gi

_HALT = "\n".join(f"  - id: {k}\n    act: \"class {k}\"" for k in range(1, 9))


def _yaml(tmp_path, *, k="6", halt=_HALT, cadence="1"):
    p = tmp_path / "delegation_interval.yaml"
    p.write_text(f"version: 1\nhalt_classes:\n{halt}\nsitting:\n  cadence_days: {cadence}\n"
                 f"  capacity_K: {k}\n", encoding="utf-8")
    return str(p)


def _ledger(n: int, rulings: str) -> str:
    return f"## Addendum {n} — x (2026-11-01)\n\nbody\n\nRULINGS: {rulings}\n\nFILES. x\n"


_PAD = "R-CL999-1 self-resolved, researched and break-tested, IN FORCE. " + "filler words here " * 30


def _assess(ledger_text: str):
    return gi.assess("2026-11-19", build_order_text="", ledger_text=ledger_text, queue_items=[], tickets=[],
                     presented=set())


# ---------------------------------------------------------------- plants (RED before the build)

def test_plant_a_ratified_file_is_read_and_never_called_unratified(tmp_path):
    """The planted K is 6, not the live 4: the receipt must READ it, not carry a constant."""
    facts = gi.interval_facts(_yaml(tmp_path, k="6"))
    r = gi.receipt_from("2026-11-19", _assess(_ledger(1200, _PAD)), interval=facts)
    assert "unratified" not in r.detail and "unruled" not in r.detail
    assert "sitting cap K = 6" in r.detail
    assert "HALT list: 8 classes" in r.detail


def test_plant_a_never_graduate_suspect_past_the_cut_is_named_with_its_classes(tmp_path):
    """The venue word sits past the receipt's 300-character cut; the leg reads the whole paragraph."""
    text = _PAD + "the order is sent to the venue."
    assert len(_PAD) > 300
    facts = gi.interval_facts(_yaml(tmp_path))
    a = _assess(_ledger(1201, text))
    r = gi.receipt_from("2026-11-19", a, interval=facts)
    assert "ADD-1201 [2]" in r.detail


def test_plant_an_unreadable_file_says_why_and_prints_no_number(tmp_path):
    facts = gi.interval_facts(str(tmp_path / "absent.yaml"))
    r = gi.receipt_from("2026-11-19", _assess(_ledger(1200, _PAD)), interval=facts)
    assert "UNREADABLE" in r.detail and "sitting cap K =" not in r.detail
    assert "unratified" not in r.detail


def test_plant_a_class_list_that_is_not_one_to_eight_is_refused(tmp_path):
    nine = _HALT + "\n  - id: 9\n    act: \"a ninth class\""
    facts = gi.interval_facts(_yaml(tmp_path, halt=nine))
    assert facts["halt"] is None and "1-8" in facts["halt_error"]
    r = gi.receipt_from("2026-11-19", _assess(_ledger(1200, _PAD)), interval=facts)
    assert "HALT list: UNREADABLE" in r.detail


# ---------------------------------------------------------------- twins (GREEN before and after)

def test_twin_the_halt_leg_never_moves_the_outcome(tmp_path):
    """A visible provisional with a never-graduate keyword stays GREEN: the leg reports, it does not grade."""
    text = _PAD + "the order is sent to the venue."
    a = gi.assess("2026-11-19", build_order_text="", ledger_text=_ledger(1201, text), queue_items=[],
                  tickets=[], presented={"ADD-1201"})
    kwargs = {"interval": gi.interval_facts(_yaml(tmp_path))} if hasattr(gi, "interval_facts") else {}
    assert gi.receipt_from("2026-11-19", a, **kwargs).outcome == "GREEN"


def test_twin_an_invisible_provisional_still_reads_amber(tmp_path):
    a = _assess(_ledger(1200, _PAD))
    kwargs = {"interval": gi.interval_facts(_yaml(tmp_path))} if hasattr(gi, "interval_facts") else {}
    assert gi.receipt_from("2026-11-19", a, **kwargs).outcome == "AMBER"


def test_the_live_ratified_file_reads_k4_and_eight_classes():
    """X24 as ratified 2026-10-06 (addendum 602): K = 4, classes 1-8."""
    facts = gi.interval_facts()
    assert facts["k"] == 4 and facts["halt"] == tuple(range(1, 9)) and facts["cadence"] == 1
