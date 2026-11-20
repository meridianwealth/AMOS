"""F91 / CL-639 and CL-640: the claim route's two gaps, each a plant and a twin.

CL-640: a claim on a module-level name written ``path::NAME`` was granted, but
the commit route names that edit ``module::NAME`` (`fold_claims.touched_symbols`),
so the claim refused no peer and the holder's own edit read "outside" it. 106
of 1,029 named claims on the live claims ledger had that form (measured
2026-11-11, research/R-CL639-CL640-claim-route.md).

CL-639: a row ruled in part, whose still-open part is deferred to a measurement
this cluster's own build makes, blocked the build that makes it (CL-616's bar,
F149's claim refused twice, the override typed by Hussain).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import fold_claims as FCL  # noqa: E402

SRC = '''"""doc."""
import os

LIMIT = 3
OTHER = 4


def f():
    return LIMIT
'''
EDIT_LIMIT = SRC.replace("LIMIT = 3", "LIMIT = 5")
EDIT_OTHER = SRC.replace("OTHER = 4", "OTHER = 6")


def _ledger(tmp_path):
    return str(tmp_path / "claims.jsonl")


def _state(tmp_path, *claims):
    led = _ledger(tmp_path)
    for session, cluster, units in claims:
        FCL.claim(led, session, cluster, units, on="2026-11-11")
    return FCL.fold(FCL.load(led))


# ------------------------------------------------------------------ CL-640 --

def test_cl640_plant_a_bare_name_claim_on_a_constant_refuses_a_peers_edit(tmp_path):
    st = _state(tmp_path, ("holder", "A", ["m.py::LIMIT"]))
    touched, new = FCL.touched_symbols(SRC, EDIT_LIMIT)
    assert touched == {"module::LIMIT"}
    reasons = FCL.check_commit(st, "peer", "m.py", touched, new)
    assert reasons and "claimed by holder/A" in reasons[0]


def test_cl640_twin_a_peer_editing_an_unclaimed_constant_passes(tmp_path):
    st = _state(tmp_path, ("holder", "A", ["m.py::LIMIT"]))
    touched, new = FCL.touched_symbols(SRC, EDIT_OTHER)
    # the file is claimed, so the peer must hold what it touches: refused as
    # OUTSIDE its own claim, never as the holder's name
    reasons = FCL.check_commit(st, "peer", "m.py", touched, new)
    assert not any("holder" in r for r in reasons)
    st2 = _state(tmp_path / "b", ("holder", "A", ["m.py::LIMIT"]),
                 ("peer", "B", ["m.py::OTHER"]))
    assert FCL.check_commit(st2, "peer", "m.py", touched, new) == []


def test_cl640_plant_the_holder_may_edit_the_constant_it_claimed_bare(tmp_path):
    st = _state(tmp_path, ("holder", "A", ["m.py::LIMIT"]))
    touched, new = FCL.touched_symbols(SRC, EDIT_LIMIT)
    assert FCL.check_commit(st, "holder", "m.py", touched, new) == []


def test_cl640_plant_the_two_spellings_of_one_constant_collide_at_claim_time(tmp_path):
    led = _ledger(tmp_path)
    FCL.claim(led, "holder", "A", ["m.py::LIMIT"], on="d")
    d = FCL.claim(led, "peer", "B", ["m.py::module::LIMIT"], on="d")
    assert d.verb == "wait" and d.holders == [["holder", "A"]]


def test_cl640_twin_different_constants_and_a_function_do_not_collide(tmp_path):
    led = _ledger(tmp_path)
    FCL.claim(led, "holder", "A", ["m.py::LIMIT"], on="d")
    assert FCL.claim(led, "peer", "B", ["m.py::module::OTHER"], on="d").verb == "claim"
    assert FCL.claim(led, "third", "C", ["m.py::f"], on="d").verb == "claim"


def test_cl640_pseudo_names_are_never_aliased():
    # `module::<expr>` is a statement class, not a binding: it must not match a
    # def or constant that happens to be spelled `<expr>`
    assert FCL.name_key("module::<expr>") == "module::<expr>"
    assert FCL.name_key("module::LIMIT") == "LIMIT"
    assert FCL.name_key("f") == "f"
    assert FCL.name_key(None) is None


def test_cl640_a_claim_is_stored_in_the_form_the_commit_route_reads():
    units, notes = FCL.canonical_units(
        ["m.py::LIMIT", "m.py::f", "m.py::module::OTHER", "m.py::GHOST", "m.py",
         "README.md::x"],
        lambda p: SRC if p == "m.py" else None)
    assert units == ["README.md::x", "m.py", "m.py::GHOST", "m.py::f",
                     "m.py::module::LIMIT", "m.py::module::OTHER"]
    # a name the file does not bind is kept and SAID: it guards that name only
    # once it is created, never silently nothing
    assert any("m.py::GHOST" in n for n in notes)
    assert not any("LIMIT" in n for n in notes)


def test_cl640_the_tool_records_the_canonical_form(tmp_path, monkeypatch):
    from tools import fold_claim as TOOL
    from adaptive_apex.governance import session_binding as SB
    from adaptive_apex.governance import sanction_ladder as LAD
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "m.py").write_text(SRC, encoding="utf-8")
    monkeypatch.setattr(SB, "route_refusal", lambda *a, **k: None)
    monkeypatch.setattr(LAD, "live_standing", lambda *a, **k: None)
    # F247 / CL-921: an unknown key is refused, so "X" is a KNOWN cluster no ruling holds (the sitting read
    # empty); this test is the canonical spelling of a claimed unit, not the ruling check
    from tools import fold_clusters as FC

    class _Known:
        key, alone, rows = "X", False, ()
    monkeypatch.setattr(TOOL, "_cluster", lambda key: _Known)
    monkeypatch.setattr(FC, "ruling_blocked", lambda q, live=None: {})
    monkeypatch.setattr(TOOL.SC, "rev", lambda *a, **k: "f" * 40)
    led = _ledger(tmp_path)
    rc = TOOL.main(["claim", "X", "--session", "s", "--fn", "m.py::LIMIT"],
                   repo=str(repo), ledger=led, queue_ids=set())
    assert rc == 0
    row = FCL.load(led)[-1]
    assert row["units"] == ["m.py::module::LIMIT"]


# ------------------------------------------------------------------ CL-639 --

#: CL-616's Needs-a-ruling cell as it stood in vault 1686501 (2026-11-10), when
#: F149's claim was refused and Hussain typed the override
CL616_MID = (' **YES** — the roles, each role\'s authority and model tier are '
             'Hussain\'s (governance); the settings write waits for his word at the '
             'terminal *Dated note 2026-11-10 (Hussain, via amos-assistant):* RULED '
             '(ledger addendum 1122): "recommendation taken"; the qualification bar '
             'for judgement roles still open (Hussain sets it on the 30-case '
             'requalification, amendment under addendum 1122). ')
#: the writer's own --still-open form in the deferral grammar it already reads
#: (`ruling_record._DEFERRED`, CL-500)
WRITER_FORM = ('**YES** — the bars *Dated note 2026-10-30 (Hussain, via '
               'amos-assistant):* RULED (ledger addendum 1006): "yes"; the fake and '
               'catch bars still open, set by him after reading the measurement.')
#: partly ruled, the open part a SEPARATE decision: these must still block
CL48 = ('**YES** — each record-to-action link is a ruling to close *Dated note '
        '2026-10-16 (Hussain, via amos-assistant):* link 1 R-CL48-1 RULED (ledger '
        'addendum 764, commit 34d9020) as the design, B refused; links 2 and 4 still '
        'open; link 3 pends addenda 763 / 769.')
CL521 = ('**YES** — the two questions *Dated note 2026-11-04 (Hussain, via '
         'amos-assistant):* RULED (ledger addendum 1063): "yes"; question (ii) is '
         'still OWED: how a decision whose delay bound exceeds its bar is priced.')
CL45 = ('**YES** *Dated note 2026-10-16 (Hussain, via adaptive-apex-oneclick-prod-07):* '
        'RULED (ledger addendum 767): "yes"; option (D) is the step; the object '
        'choice (A against B) and the merge line are still open and his.')
MIXED = ('**YES** — x *Dated note 2026-11-01 (Hussain):* RULED (ledger addendum '
         '1000): "yes"; the bar still open, set by him after the run; the venue '
         'choice still open.')
WHOLLY_OWED = '**YES** — which source the live bar loop reads per venue'


def test_cl639_plant_a_part_deferred_to_the_builds_measurement_does_not_block():
    from adaptive_apex.governance import claim_readiness as CR
    r = CR.read_block("CL-616", CL616_MID, held={1122})
    assert r.verdict == CR.DEFERRED_TO_BUILD
    assert "30-case requalification" in r.clause
    assert CR.read_block("CL-246", WRITER_FORM, held={1006}).verdict == CR.DEFERRED_TO_BUILD


@pytest.mark.parametrize("cid,cell", [("CL-48", CL48), ("CL-521", CL521),
                                       ("CL-45", CL45), ("CL-X", MIXED),
                                       ("CL-629", WHOLLY_OWED)])
def test_cl639_twin_every_other_owed_row_still_blocks(cid, cell):
    from adaptive_apex.governance import claim_readiness as CR
    r = CR.read_block(cid, cell, held={764, 1063, 767, 1000})
    assert r.verdict == CR.BLOCKS, (cid, r)


def test_cl639_a_deferral_citing_no_ledger_addendum_still_blocks():
    from adaptive_apex.governance import claim_readiness as CR
    # the vault is narrative; a RULED read stands only on an addendum the
    # ledger holds (rulings._fault_log_items' own rule)
    assert CR.read_block("CL-616", CL616_MID, held={999}).verdict == CR.BLOCKS
    assert CR.read_block("CL-616", CL616_MID, held=None).verdict == CR.BLOCKS


def test_cl639_an_unreadable_or_missing_cell_blocks():
    from adaptive_apex.governance import claim_readiness as CR
    assert CR.read_block("CL-1", None, held={1}).verdict == CR.BLOCKS
    assert CR.read_block("CL-1", "", held={1}).verdict == CR.BLOCKS


def _tool_world(tmp_path, monkeypatch, cells):
    from tools import fold_claim as TOOL
    from adaptive_apex.governance import session_binding as SB
    from adaptive_apex.governance import sanction_ladder as LAD

    class C:
        key = "F149-AGENT-ROLE-REGISTRY"
        alone = False
    monkeypatch.setattr(SB, "route_refusal", lambda *a, **k: None)
    monkeypatch.setattr(LAD, "live_standing", lambda *a, **k: None)
    monkeypatch.setattr(TOOL, "_cluster", lambda key: C)
    monkeypatch.setattr(TOOL.SC, "rev", lambda *a, **k: "f" * 40)
    from tools import fold_clusters as FC
    monkeypatch.setattr(FC, "ruling_blocked",
                        lambda q, live=None: {C.key: sorted(cells)})
    monkeypatch.setattr(TOOL, "_block_cells", lambda ids, repo: (
        {i: cells[i] for i in ids}, {1122, 764}))
    return TOOL


def test_cl639_plant_the_tool_grants_and_records_a_build_deferred_claim(tmp_path, monkeypatch, capsys):
    TOOL = _tool_world(tmp_path, monkeypatch, {"CL-616": CL616_MID})
    led = _ledger(tmp_path)
    rc = TOOL.main(["claim", "F149", "--session", "s", "--file", "a.py"],
                   repo=str(tmp_path), ledger=led, queue_ids={"CL-616"})
    out = capsys.readouterr().out
    assert rc == 0, out
    assert "DEFERRED TO THIS BUILD" in out and "set nothing it leaves open" in out
    row = FCL.load(led)[-1]
    assert row["verb"] == "claim"
    assert "30-case requalification" in row["deferred"]["CL-616"]


def test_cl639_twin_the_tool_still_refuses_a_row_owed_before_the_build(tmp_path, monkeypatch, capsys):
    TOOL = _tool_world(tmp_path, monkeypatch, {"CL-616": CL616_MID, "CL-48": CL48})
    led = _ledger(tmp_path)
    rc = TOOL.main(["claim", "F149", "--session", "s", "--file", "a.py"],
                   repo=str(tmp_path), ledger=led, queue_ids={"CL-616", "CL-48"})
    out = capsys.readouterr().out
    assert rc == 1 and "ruling-blocked by CL-48" in out and "CL-616" not in out.split("ruling-blocked by")[1].split("\n")[0]
    assert FCL.load(led) == []


# --------------------------------------------------------- the gate itself --

def test_the_gate_reads_green_and_each_plant_reads_red():
    import importlib
    import re
    mc = importlib.import_module("scripts.mc_cl639_cl640_claims")
    assert mc.main(["--worlds", "200", "--seed", "639"]) == 0
    keep_nk = FCL.name_key
    from adaptive_apex.governance import claim_readiness as CR
    keep_m = CR._MEASUREMENT
    try:
        assert mc.main(["--worlds", "200", "--seed", "639", "--plant", "name_key"]) == 1
    finally:
        FCL.name_key = keep_nk
    try:
        assert mc.main(["--worlds", "200", "--seed", "639", "--plant", "measurement"]) == 1
    finally:
        CR._MEASUREMENT = keep_m
    assert isinstance(keep_m, re.Pattern)
