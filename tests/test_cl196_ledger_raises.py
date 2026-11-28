"""CL-196 — the rulings sitting reads a ledger RULINGS paragraph clause by clause.

Before 2026-10-09 `adaptive_apex/alerts/rulings.py` `_ledger_items` read the FIRST physical line, asked for
the word "raised" anywhere, and dropped a line that LED with "none". So a raise after a leading count of what
was not done was hidden (584, 589, 591, 629), a negated "raised" was asked (528, 531, 534, 574), a raise
wrapped onto a later line was never read, and a paragraph enumerating nine rulings (672) was one item that one
ticket would settle. research/R-CL196-ledger-raises.md is the reasoning; scripts/mc_cl196_ledger_raises.py is
the gate. No model is called.
"""
from __future__ import annotations

import json
import os

import pytest

from adaptive_apex.alerts import rulings as RL
from adaptive_apex.alerts import rules as AR

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIVE_LEDGER = os.path.join(REPO, "MILESTONE_LEDGER.md")

FAULTS = """# register

| Seq | id | What | Owner | Tier | Workstream | Milestone | Blocked on | Done when | Status |
|---|---|---|---|---|---|---|---|---|---|
| G01 | CP-ONE | a build | engineering | 2 | cost | M14 | — | tests pass | OPEN |

| ID | Fault | Where | What happens today | Evidence | Why it matters/proposal | Owner | Needs a ruling | Register row | Status |
|---|---|---|---|---|---|---|---|---|---|
| **CL-34** | A budget share | `x.py` | open | measured | none | eng | **YES** — the share | — | OPEN |
| **CL-65** | Figures | `y.py` | open | measured | none | eng | no | — | OPEN |
| **CL-115** | A ruling cited | `z.py` | fixed | measured | none | eng | no | — | FIXED 2026-10-07 |
"""


def _estate(tmp_path, ledger: str):
    vault = tmp_path / "vault"; (vault / "05-build").mkdir(parents=True)
    (vault / "05-build" / "open-items.md").write_text(FAULTS, encoding="utf-8")
    repo = tmp_path / "repo"; repo.mkdir()
    (repo / "MILESTONE_LEDGER.md").write_text(ledger, encoding="utf-8")
    (repo / "data" / "health").mkdir(parents=True)
    for f in ("work_orders.jsonl", "closure_chain.jsonl"):
        (repo / "data" / "health" / f).write_text("", encoding="utf-8")
    return str(repo), str(vault)


def _ids(repo, vault):
    return {it.id: it for it in RL._ledger_items(repo, vault)}


def _add(n, rulings, body="body", after=""):
    return f"\n## Addendum {n} — title {n}\n{body}\nRULINGS: {rulings}\nFILES: none.\n{after}\n"


# ---------------------------------------------------------------- the defect, both directions --

def test_a_leading_none_scopes_over_its_own_clause_and_the_raise_after_it_is_asked(tmp_path):
    led = _add(629, "none taken and none self-resolved. ONE RAISED for Hussain: R-ECON-2's trigger is true, "
                    "so the consequent is UNAPPLIED.")
    items = _ids(*_estate(tmp_path, led))
    assert list(items) == ["ADD-629"]
    assert items["ADD-629"].waits_on.startswith("ONE RAISED for Hussain: R-ECON-2")


@pytest.mark.parametrize("line", [
    "**resolved by research, not raised.** The renewal requires it.",
    "**two resolved by research, neither raised.** X16's deferred choice.",
    "one acted on (Hussain's \"confirming\"). None raised.",
    "none raised. Addendum 601 raises none and 599 raised none.",
    "none needed. A restoring value is recorded as a contradiction rather than raised.",
    "none resolved, none newly raised.",
])
def test_a_negated_raise_is_never_asked(tmp_path, line):
    assert _ids(*_estate(tmp_path, _add(560, line))) == {}


def test_the_whole_paragraph_is_read_not_its_first_line(tmp_path):
    led = _add(589, "**none raised, and that is the finding of station 4** — the route was\n"
                    "already ruled by addendum 238 and obeyed. ONE\n"
                    "item is surfaced for Hussain and deliberately NOT taken: the basis for\nthe arms.")
    items = _ids(*_estate(tmp_path, led))
    assert list(items) == ["ADD-589"] and "the basis for the arms" in items["ADD-589"].waits_on


def test_an_enumerated_raise_is_one_item_per_element_and_a_ticket_settles_only_its_own(tmp_path):
    led = _add(672, "Raised for Hussain, three owed, none resolved here: L03.b holdout floor, span or count; "
                    "L05.a step basis; L06.c per-interval staleness. Eleven shadow-only provisionals ride CL-105.")
    repo, vault = _estate(tmp_path, led)
    items = _ids(repo, vault)
    assert sorted(items) == ["ADD-672.L03.b", "ADD-672.L05.a", "ADD-672.L06.c"]
    it = items["ADD-672.L05.a"]
    RL.record_ticket(repo, it, disposition="ACCEPT_DEFAULT", formulation="x", his_words="x", now=1.0, day="2026-10-09")
    left = {i.id for i in RL.queue(repo, vault) if i.source == "ledger"}
    assert left == {"ADD-672.L03.b", "ADD-672.L06.c"}


def test_a_lettered_enumeration_keeps_its_letters(tmp_path):
    led = _add(551, "Raised, none resolved: (a) the ratchet bands (proposed 0.5 / 0.9); (b) the ack-SLO of 7 days; "
                    "(c) whether the digest may name the route.")
    items = _ids(*_estate(tmp_path, led))
    assert sorted(items) == ["ADD-551.a", "ADD-551.b", "ADD-551.c"]
    assert "0.5 / 0.9" in items["ADD-551.a"].proposed


def test_a_single_unenumerated_raise_keeps_the_addendum_id(tmp_path):
    """Back-compatible with every id the sitting has handed out: `ADD-N` still names a one-raise addendum."""
    led = _add(541, "Raised, none resolved: the ratchet bands (proposed 0.5 / 0.9 / 28 d).")
    assert list(_ids(*_estate(tmp_path, led))) == ["ADD-541"]


def test_owed_by_another_phrasing_is_owed(tmp_path):
    led = (_add(625, "none taken. The precision-scaling of the paper weight remains his and untaken.")
           + _add(673, "none asked; Q2 self-resolved PROVISIONAL as builds-only; Q1 (row split) left to Hussain, not built."))
    items = _ids(*_estate(tmp_path, led))
    assert set(items) == {"ADD-625", "ADD-673"}
    assert "Q1 (row split)" in items["ADD-673"].waits_on and "Q2" not in items["ADD-673"].waits_on


def test_a_dash_open_decision_is_owed_and_a_row_status_open_is_not():
    """`tests/test_alerts.py` pins "(a) which lenses are P1 — OPEN" as a raise; a bare OPEN is a row's STATUS
    (`HC-DQ-6` is OPEN, 428; returns to OPEN, 491) and read as a cue it cost three false asks and found none."""
    assert [r.kind for r in RL.ledger_raises("(a) which lenses are P1 — OPEN.")] == ["OWED"]
    assert RL.ledger_raises("none. Nothing is claimed built and `HC-DQ-6` is OPEN.") == []
    assert RL.ledger_raises("(c) CL-171 is logged, OPEN, not fixed.") == []


def test_engineering_readings_and_findings_are_not_his(tmp_path):
    led = (_add(645, "none taken. One engineering reading surfaced, not a ruling: the blocking line is the file.")
           + _add(566, "none new; four probe admissions surfaced as findings for the register."))
    assert _ids(*_estate(tmp_path, led)) == {}


# ---------------------------------------------------------------- CL-105 is not decided here --

def test_a_provisional_is_routed_exactly_as_before_never_newly_asked(tmp_path):
    led = (_add(663, "none asked and none owed to Hussain by this act. Three decisions SELF-RESOLVED under the "
                     "delegation, PROVISIONAL until his confirm.")
           + _add(592, "one self-ruled under the standing instruction — marked for Hussain's confirm."))
    assert _ids(*_estate(tmp_path, led)) == {}


def test_a_provisional_the_old_reader_asked_stays_asked_under_its_old_id(tmp_path):
    """612's line was asked before CL-196 and must still be: whether provisionals enter the sitting is
    CL-105's ruling, and `HC.governance.interval` matches the queue by this id."""
    led = _add(612, "Raised for Hussain — (a) `R-F21-1` on CL-94 is SELF-RESOLVED PROVISIONALLY, awaiting his confirm.")
    items = _ids(*_estate(tmp_path, led))
    assert list(items) == ["ADD-612"] and items["ADD-612"].waits_on.startswith("self-resolved under delegation")


# ---------------------------------------------------------------- retirement --

def test_a_raise_carried_by_an_asked_fault_row_is_not_asked_twice(tmp_path):
    led = _add(627, "none taken. CL-34's budget share remains Hussain's, held in another sitting.")
    repo, vault = _estate(tmp_path, led)
    assert _ids(repo, vault) == {}
    assert "CL-34" in {i.id for i in RL.queue(repo, vault)}


def test_a_raise_naming_a_closed_or_unasked_fault_row_stays_asked(tmp_path):
    """A fault FIXED is not a ruling GIVEN (CL-115 was fixed by the act that raised R-ECON-2's consequent),
    and an OPEN row reading `no` while the ledger says owed is a contradiction to ask (R4 clause (a))."""
    led = (_add(619, "none taken. R-ECON-2 still owed (CL-115's second half).")
           + _add(661, "none taken. CL-65's figures are derived here and OWED back to Hussain, not wired."))
    assert set(_ids(*_estate(tmp_path, led))) == {"ADD-619", "ADD-661"}


def test_a_dated_note_naming_one_item_retires_only_that_item(tmp_path):
    led = (_add(672, "Raised for Hussain: L03.b holdout floor; L05.a step basis; L06.c staleness.")
           + _add(680, "none raised.", after="*Dated note — ADD-672.L05.a RULED by Hussain: \"span\" (quoted).*\n"
                                             "*Dated note — ADD-672.L06.c CARRIED BY ADD-679.b, the same decision.*"))
    assert set(_ids(*_estate(tmp_path, led))) == {"ADD-672.L03.b"}


def test_the_waiting_noun_is_not_a_disposition(tmp_path):
    led = (_add(672, "Raised for Hussain: L03.b holdout floor; L05.a step basis.")
           + _add(680, "none raised.", after="*Dated note — ADD-672.L05.a awaiting his confirm.*"))
    assert set(_ids(*_estate(tmp_path, led))) == {"ADD-672.L03.b", "ADD-672.L05.a"}


def test_a_bare_addendum_id_in_a_note_retires_the_whole_addendum(tmp_path):
    led = (_add(551, "Raised: (a) one; (b) two.")
           + _add(560, "none raised.", after="*Dated note — ADD-551 RATIFIED in full: \"yes for all\".*"))
    assert _ids(*_estate(tmp_path, led)) == {}


def test_the_old_whole_addendum_note_still_retires(tmp_path):
    led = (_add(540, "Raised, none resolved: (a) enable it; (b) quiet hours.")
           + "\n*Dated note 2026-10-03, rulings (a)-(b) of addendum 540 RESOLVED at the proposed values.*\n")
    assert _ids(*_estate(tmp_path, led)) == {}


# ---------------------------------------------------------------- the P1 alert reads the same way --

def _newest(tmp_path, rulings):
    root = tmp_path / "r"; root.mkdir(exist_ok=True)
    (root / "MILESTONE_LEDGER.md").write_text(_add(700, "none raised.") + _add(701, rulings), encoding="utf-8")
    return AR.ruling_raised(str(root))[0]


def test_the_newest_addendum_alert_sees_a_raise_after_a_leading_none(tmp_path):
    c = _newest(tmp_path, "none taken and none self-resolved. ONE RAISED for Hussain: the haircut.")
    assert len(c) == 1 and "ONE RAISED for Hussain" in c[0].lines[0]


def test_the_newest_addendum_alert_is_silent_on_a_negated_raise_and_on_a_provisional(tmp_path):
    assert _newest(tmp_path, "two resolved by research, neither raised.") == []
    assert _newest(tmp_path, "none asked. One self-resolved, PROVISIONAL until his confirm.") == []


# ---------------------------------------------------------------- the live ledger (append-only) --

LIVE_PARAS = {}


def _live(n):
    if not LIVE_PARAS:
        import re
        text = open(LIVE_LEDGER, encoding="utf-8", errors="replace").read()
        parts = re.split(r"^## Addendum (\d+)", text, flags=re.M)
        for i in range(1, len(parts) - 1, 2):
            LIVE_PARAS.setdefault(int(parts[i]), RL.rulings_paragraph(parts[i + 1]))
    return LIVE_PARAS.get(n, "")


@pytest.mark.skipif(not os.path.exists(LIVE_LEDGER), reason="no live ledger")
@pytest.mark.parametrize("n", [584, 589, 591, 629])
def test_the_four_addenda_the_row_names_each_put_an_owed_raise(n):
    """CL-196's measured victims, read from the append-only ledger: parsing only, not retirement."""
    assert any(r.kind == "OWED" for r in RL.ledger_raises(_live(n)))


@pytest.mark.skipif(not os.path.exists(LIVE_LEDGER), reason="no live ledger")
@pytest.mark.parametrize("n", [528, 531, 534, 574])
def test_the_four_addenda_the_old_reader_asked_wrongly_put_nothing(n):
    assert [r for r in RL.ledger_raises(_live(n)) if r.kind == "OWED"] == []


@pytest.mark.skipif(not os.path.exists(LIVE_LEDGER), reason="no live ledger")
def test_the_nine_of_672_are_nine_items():
    labels = [r.label for r in RL.ledger_raises(_live(672)) if r.kind == "OWED"]
    assert labels == ["L03.b", "L05.a", "L06.c", "L18.c", "L22.c", "L24.d", "L26.a", "L14.b", "L36.b"]
