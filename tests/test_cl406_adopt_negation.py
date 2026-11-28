"""F109 / CL-406 — the adopt authority reads negation through ONE reader, the clause reader
(`ruling_record.is_ruled_segment` / `verb_negated`, CL-394), and no longer through its own `_NEG`.

Every case goes through `adopt_authority.resolve`, the function `tools/release.py adopt` calls, on an
addendum block that NAMES the release and carries a quote, so only the negation reading decides.
PLANT: the retired guard, reproduced here verbatim, refuses real rulings the clause reader keeps.
TWIN: those rulings now authorise, and every negated, hypothetical or struck one is still refused, on
both routes into the adopt (a RULINGS segment and a dated-note head). Gate:
`scripts/mc_cl406_adopt_negation.py`; research: `research/R-CL406-adopt-negation.md`.
"""
from __future__ import annotations

import ast
import json
import re
from pathlib import Path

import pytest

from adaptive_apex.governance import adopt_authority as AA

REPO = Path(__file__).resolve().parents[1]
RID = "r20261027-abc1234"
COMMIT = "abc1234" + "0" * 33
#: the guard CL-406 retired, verbatim from adopt_authority.py at 6f199556 (the plant)
RETIRED_NEG = re.compile(r"\b(?:none|not|never|nothing|no)\b[^;.]{0,20}?\b(?:ruled|ratified)\s+by\s+Hussain\b", re.I)
RETIRED_VERB = re.compile(r"\b(?:ruled|ratified)\s+by\s+Hussain\b", re.I)


def _retired_affirmed(seg: str) -> bool:
    return any(not RETIRED_NEG.search(seg[max(0, v.start() - 30):v.end()]) for v in RETIRED_VERB.finditer(seg))


def _rulings(seg: str, n: int = 2101) -> str:
    return f"## Addendum {n} — t\n\nAdopting release {RID}. He answered *\"yes\"*.\n\nRULINGS: {seg}\nFILES: none.\n"


def _note(head: str, n: int = 2102) -> str:
    return f"## Addendum {n} — t\n\nAdopting release {RID}.\n\n*{head}*\n\nRULINGS: none asked in this act.\nFILES: none.\n"


def _status(block: str, token: str) -> str:
    return AA.resolve(token, ledger_text=block, release_id=RID, commit=COMMIT).status


def test_the_module_carries_no_negation_reader_of_its_own():
    src = (REPO / "adaptive_apex" / "governance" / "adopt_authority.py").read_text(encoding="utf-8")
    names = {t.id for node in ast.walk(ast.parse(src)) if isinstance(node, ast.Assign)
             for t in node.targets if isinstance(t, ast.Name)}
    defs = {node.name for node in ast.walk(ast.parse(src)) if isinstance(node, ast.FunctionDef)}
    assert "_NEG" not in names and "_VERB" not in names and "_affirmed" not in defs
    # and no other regex in it reads the ruled-by verb: that question belongs to ruling_record
    assert not re.search(r"re\.compile\([^)]*by\\s\+Hussain", src)


@pytest.mark.parametrize("seg", [
    "R-CL7001-1 — never charge it — RULED by Hussain",
    "R-CL7002-1: no default, no nearest match: ratified by Hussain",
    "R-CL7003-1 not only builds but RATIFIED by Hussain",
])
def test_a_real_ruling_the_retired_guard_refused_now_authorises(seg):
    assert not _retired_affirmed(seg)                                  # the plant: refused at HEAD
    rid = seg.split()[0].rstrip(":")
    assert _status(_rulings(seg), rid) == AA.AUTHORISED                # the twin
    assert _status(_rulings(seg), "ADD-2101") == AA.AUTHORISED


@pytest.mark.parametrize("seg", [
    "R-CL7101-1 built. Nothing ruled by Hussain in this act",
    "R-CL7102-1 built. Neither ruled by Hussain",
    "R-CL7103-1 to be ratified by Hussain at the next sitting",
    "R-CL7104-1 stands until ratified by Hussain",
    "R-CL7105-1 would be ruled by Hussain if the sitting reached it",
    "R-CL7106-1 is not yet ratified by Hussain",
    "~~R-CL7107-1 RULED by Hussain, *\"no\"*~~ R-CL7107-1 re-opened",
])
def test_a_negated_hypothetical_or_struck_ruling_never_authorises(seg):
    rid = re.search(r"R-CL\d+-1", seg).group(0)
    assert _status(_rulings(seg), rid) != AA.AUTHORISED
    assert _status(_rulings(seg), "ADD-2101") != AA.AUTHORISED


@pytest.mark.parametrize("head,ok", [
    ('Dated note 2026-10-20 (prod-x) — R-CL7201-1 RATIFIED by Hussain, "adopt it"', True),
    ('Dated note 2026-10-20 (prod-x) — R-CL7202-1 CONFIRMED by Hussain in session, "go"', True),
    ('Dated note 2026-10-20 (prod-x) — R-CL7203-1 was never RATIFIED by Hussain, "go" unsent', False),
    ('Dated note 2026-10-20 (prod-x) — R-CL7204-1 would be CONFIRMED by Hussain if asked, "go"', False),
    ('Dated note 2026-10-20 (prod-x) — R-CL7205-1 awaiting being RULED by Hussain, "go"', False),
])
def test_the_note_route_reads_negation_through_the_same_reader(head, ok):
    rid = re.search(r"R-CL\d+-1", head).group(0)
    assert (_status(_note(head), rid) == AA.AUTHORISED) is ok


def test_the_gates_record_is_green_on_its_preregistration():
    folder = REPO / "artifacts" / "mc_cl406_adopt_negation"
    rec = json.loads((folder / "run_2026-10-27.json").read_text(encoding="utf-8"))
    sha = (folder / "prereg_sha1.txt").read_text(encoding="utf-8").strip()
    assert rec["verdict"].startswith("GREEN") and rec["preregistration_sha1"] == sha
    assert all(rec["invariants"].values()) and rec["lost_count"] == 0
    assert all(v["D1"]["false_authorised"] == 0 for v in rec["synth"].values())
