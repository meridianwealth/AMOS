"""CL-684 (F168): earned authority, built as R-CL684-1 was ruled (Hussain, "yes", bar 30; ledger note under
addendum 1250, 393c3618). `adaptive_apex/governance/earned_authority.py` reads the operator's file
`config/delegation_interval.yaml` `earned_authority`, counts his ruled record per class, and routes a queued
item in a class HE graduated to "engineering acts and reports after" unless the 1-in-5 audit draws it.

THE PLANT (`test_plant_*`, RED on the parent 0b24ff89/b8122f36): a class graduated in the file still reached
him one item at a time, because nothing read `earned_authority`. THE TWIN (`test_twin_*`): with no class
graduated (the file as ruled on 2026-11-16), the same item is asked exactly as before.
"""
from __future__ import annotations

import os

import pytest

from adaptive_apex.alerts import rulings as RL
from adaptive_apex.governance import earned_authority as EA

REAL = EA.DELEGATION_PATH

SEQ = """# Open items

| Seq | id | What | Owner | Tier | Workstream | Milestone | Blocked on | Done when | Status |
|---|---|---|---|---|---|---|---|---|---|
| G01 | CP-ONE | a build | engineering | 2 | cost | M14 | — | tests pass | OPEN |
"""

HEAD = """
## Open items in the creation loop — the fault log

| ID | Fault | Where | What happens today | Evidence | Why it matters/proposal | Owner | Needs a ruling | Register row | Status |
|---|---|---|---|---|---|---|---|---|---|
"""


def _row(cid, fault, needs, status="OPEN"):
    return f"| **{cid}** | {fault} | `t.py` | ok | none | RECOMMEND: tidy it | eng | {needs} | — | {status} |\n"


def _ruled(cid, fault, words, day="2026-11-10"):
    return _row(cid, fault, f'**YES** — tidy *Dated disposition {day}: RULED by Hussain, "{words}", addendum 501*',
                status="CLOSED")


def _drawn(i):
    return EA.audit_drawn(i, EA.load_spec(REAL))


def _ids(drawn, n=1, start=100):
    out, i = [], start
    while len(out) < n:
        if _drawn(f"CL-{i}") is drawn:
            out.append(f"CL-{i}")
        i += 1
    return out


def _estate(tmp_path, rows):
    vault = tmp_path / "vault"; (vault / "05-build").mkdir(parents=True)
    (vault / "05-build" / "open-items.md").write_text(SEQ + HEAD + "".join(rows), encoding="utf-8")
    repo = tmp_path / "repo"; repo.mkdir()
    (repo / "MILESTONE_LEDGER.md").write_text("# ledger\n\n## Addendum 501 — x\nRULINGS. none.\nFILES. none.\n",
                                              encoding="utf-8")
    (repo / "data" / "health").mkdir(parents=True)
    for f in ("work_orders.jsonl", "closure_chain.jsonl"):
        (repo / "data" / "health" / f).write_text("", encoding="utf-8")
    return str(repo), str(vault)


def _yaml(tmp_path, graduated="  graduated: []\n", **subs):
    text = open(REAL, encoding="utf-8").read()
    assert text.count("  graduated: []\n") == 1
    text = text.replace("  graduated: []\n", graduated)
    for old, new in subs.items():
        old = old.replace("__", " ")
        assert old in text, old
        text = text.replace(old, new)
    p = tmp_path / "delegation_interval.yaml"; p.write_text(text, encoding="utf-8")
    return str(p)


GRAD_FIXTURE = """  graduated:
    - id: "fixture-tidy"
      halt_class: null
      pattern: "fixture reader"
      since: "2026-11-12"
      ruled: "a planted ruling"
      reversible_in_repo: true
"""


# ------------------------------------------------------------- the file --

def test_the_operators_file_carries_r_cl684_1_as_ruled_and_graduates_nothing_yet():
    s = EA.load_spec(REAL)
    assert s.min_rulings == 30 and s.changes_allowed == 0 and s.audit_one_in == 5
    assert EA.RULED_NEVER <= s.never == frozenset({1, 2, 3, 6})
    assert s.graduated == ()                                   # no class met the bar on 2026-11-16


@pytest.mark.parametrize("subs,graduated,why", [
    ({"min_rulings:__30": "min_rulings: 20"}, None, "ruled 30"),
    ({"changes_allowed:__0": "changes_allowed: 1"}, None, "ruled none"),
    ({"never_graduate:__[1,__2,__3,__6]": "never_graduate: [1, 2, 3]"}, None, "must hold"),
    ({"one_in:__5": "one_in: 1"}, None, "not a ruled audit"),
    ({}, GRAD_FIXTURE.replace("halt_class: null", "halt_class: 1"), "never-graduate class 1"),
    ({}, GRAD_FIXTURE.replace("halt_class: null", "halt_class: 6"), "never-graduate class 6"),
    ({}, GRAD_FIXTURE.replace("      reversible_in_repo: true\n", ""), "reversible_in_repo"),
    ({}, GRAD_FIXTURE.replace('"fixture reader"', '"(unclosed"'), "does not compile"),
])
def test_a_file_that_is_not_the_ruling_delegates_nothing(tmp_path, subs, graduated, why):
    p = _yaml(tmp_path, graduated or "  graduated: []\n", **subs)
    with pytest.raises(EA.SpecUnavailable, match=why.replace("(", r"\(")):
        EA.load_spec(p)


def test_an_absent_file_or_block_refuses(tmp_path):
    with pytest.raises(EA.SpecUnavailable):
        EA.load_spec(str(tmp_path / "absent.yaml"))
    p = tmp_path / "d.yaml"; p.write_text("sitting:\n  capacity_K: 4\n", encoding="utf-8")
    with pytest.raises(EA.SpecUnavailable, match="missing"):
        EA.load_spec(str(p))


# ------------------------------------------------------ reading his words --

@pytest.mark.parametrize("words", [
    "yes", "okay. approved", "your recommendation is ratified", "yes, recommendation taken", "yes for cl 481",
    "A10's recommendation is accepted", "recommendation taken and ruling given", "accepted",
    "(1) a frozen, committed list of the bad rows (recommended; 0 leaks)",
])
def test_plain_accepts_measured_on_the_record_read_accept(words):
    assert EA.answer_kind(words) == EA.ACCEPT


@pytest.mark.parametrize("words", [
    "switch to option a", "mark this file as legend and retire it",
    "live trading loop shouldnt actually be trading on eodhd's bar", "i shouldnt be deciding these things",
])
def test_redirects_measured_on_the_record_read_change(words):
    assert EA.answer_kind(words) == EA.CHANGE


@pytest.mark.parametrize("words", [
    "", "a", "adopt d", "1", "yes with two conditions", "yes. but who displays that headline?",
    "yes and log that fault as well", "three routes open",
])
def test_an_answer_that_is_not_a_plain_accept_is_unread_never_an_accept(words):
    """Ambiguity: HALT. An option letter cannot be read without the row's options; an accept with a remark
    is a person's to read."""
    assert EA.answer_kind(words) == EA.UNREAD


# ---------------------------------------------------------- the standing --

def _ds(n, words="yes", text="a fixture reader tidy", day="2026-11-10"):
    return [EA.Decision(id=f"CL-{900 + i}", text=text, his_words=words, day=day) for i in range(n)]


def _by(rows, k):
    return next(s for s in rows if s.klass == k)


def test_the_bar_is_thirty_plain_accepts_with_no_change_and_nothing_unread():
    spec = EA.load_spec(REAL)
    assert _by(EA.standing(_ds(29), spec), "none").verdict == EA.UNMEASURED
    assert _by(EA.standing(_ds(30), spec), "none").verdict == EA.ELIGIBLE
    assert _by(EA.standing(_ds(29) + _ds(1, "switch to option a"), spec), "none").verdict == EA.NOT_ELIGIBLE
    assert _by(EA.standing(_ds(30) + _ds(1, "adopt d"), spec), "none").verdict == EA.NEEDS_READING
    money = EA.standing(_ds(40, text="the capital allocation fraction"), spec)
    assert _by(money, "1").verdict == EA.NEVER                  # whatever its record


def test_eligible_is_never_graduated_graduation_is_his_act():
    spec = EA.load_spec(REAL)
    lines = EA.report_lines(_ds(30), spec)
    assert "no class graduated" in lines[0] and "PUT TO HIM" in lines[1]


def test_the_first_change_after_graduation_returns_the_class_on_its_own_record(tmp_path):
    spec = EA.load_spec(_yaml(tmp_path, GRAD_FIXTURE))
    g = spec.graduated[0]
    before = _ds(3, "switch to option a", day="2026-11-01")     # before `since`: the record it graduated on
    assert EA.graduated_standing(g, before, spec).verdict == EA.GRADUATED
    after = _ds(1, "switch to option a", day="2026-11-13")
    assert EA.graduated_standing(g, after, spec).verdict == EA.RETURNED


def test_the_audit_draw_is_fixed_per_item_and_about_one_in_five():
    spec = EA.load_spec(REAL)
    assert EA.audit_drawn("CL-123", spec) == EA.audit_drawn("CL-123", spec)
    share = sum(EA.audit_drawn(f"CL-{i}", spec) for i in range(5000)) / 5000
    assert 0.18 < share < 0.22


def test_route_asks_on_every_guard(tmp_path):
    spec = EA.load_spec(_yaml(tmp_path, GRAD_FIXTURE))
    free, drawn = _ids(False)[0], _ids(True)[0]
    assert EA.route(free, "a fixture reader tidy", one_way=False, spec=spec, decisions=()) == ("inform_after", "fixture-tidy")
    assert EA.route(drawn, "a fixture reader tidy", one_way=False, spec=spec, decisions=())[0] == "ask"
    assert EA.route(free, "a fixture reader tidy", one_way=True, spec=spec, decisions=())[0] == "ask"
    assert EA.route(free, "a fixture reader moves capital", one_way=False, spec=spec, decisions=())[0] == "ask"
    assert EA.route(free, "a fixture reader gate and its bound", one_way=False, spec=spec, decisions=())[0] == "ask"
    assert EA.route(free, "something else", one_way=False, spec=spec, decisions=())[0] == "ask"
    assert EA.route(free, "a fixture reader tidy", one_way=False, spec=None, decisions=())[0] == "ask"
    ret = _ds(1, "switch to option a", day="2026-11-13")
    assert EA.route(free, "a fixture reader tidy", one_way=False, spec=spec, decisions=ret)[0] == "ask"


# ------------------------------------------------- the plant and its twin --

def _plant_rows():
    free, drawn = _ids(False)[0], _ids(True)[0]
    return free, drawn, [_row(free, "A fixture reader drops blank lines", "**YES** — tidy it"),
                         _row(drawn, "A fixture reader drops tabs", "**YES** — tidy it")]


def test_plant_a_graduated_class_is_taken_and_reported_after_not_asked(tmp_path, monkeypatch):
    """RED on the parent: nothing read `earned_authority`, so the graduated item was still queued for him."""
    free, drawn, rows = _plant_rows()
    repo, vault = _estate(tmp_path, rows)
    monkeypatch.setattr(EA, "DELEGATION_PATH", _yaml(tmp_path, GRAD_FIXTURE))
    monkeypatch.setattr(RL, "DEFAULT_VAULT", vault)
    ids = [it.id for it in RL.queue(repo, vault)]
    assert free not in ids                                      # engineering's to take
    assert drawn in ids                                         # the 1-in-5 audit keeps this one in his sitting
    text = RL.tickets_text(repo)
    assert "fixture-tidy GRADUATED" in text and f"reported after: {free} (fixture-tidy)" in text


def test_twin_with_no_class_graduated_every_item_is_asked_as_before(tmp_path, monkeypatch):
    free, drawn, rows = _plant_rows()
    repo, vault = _estate(tmp_path, rows)
    monkeypatch.setattr(EA, "DELEGATION_PATH", REAL)
    ids = [it.id for it in RL.queue(repo, vault)]
    assert free in ids and drawn in ids


def test_an_unreadable_file_asks_everything_and_says_so(tmp_path, monkeypatch):
    free, drawn, rows = _plant_rows()
    repo, vault = _estate(tmp_path, rows)
    monkeypatch.setattr(EA, "DELEGATION_PATH", str(tmp_path / "absent.yaml"))
    monkeypatch.setattr(RL, "DEFAULT_VAULT", vault)
    assert {free, drawn} <= {it.id for it in RL.queue(repo, vault)}
    assert "earned authority: UNREADABLE, nothing is delegated" in RL.tickets_text(repo)


def test_a_graduated_class_returns_to_his_sitting_after_one_change(tmp_path, monkeypatch):
    free, drawn, rows = _plant_rows()
    repo, vault = _estate(tmp_path, rows + [_ruled("CL-990", "A fixture reader keeps nulls", "switch to option a",
                                                   day="2026-11-14")])
    monkeypatch.setattr(EA, "DELEGATION_PATH", _yaml(tmp_path, GRAD_FIXTURE))
    monkeypatch.setattr(RL, "DEFAULT_VAULT", vault)
    assert free in [it.id for it in RL.queue(repo, vault)]
    assert "fixture-tidy RETURNED" in RL.tickets_text(repo)


def test_tickets_text_reports_the_route_with_no_tickets(tmp_path, monkeypatch):
    repo, vault = _estate(tmp_path, [_ruled(f"CL-{800 + i}", "A fixture reader tidy", "yes") for i in range(30)])
    monkeypatch.setattr(EA, "DELEGATION_PATH", REAL)
    monkeypatch.setattr(RL, "DEFAULT_VAULT", vault)
    text = RL.tickets_text(repo)
    assert text.startswith("no tickets on the record")
    assert "earned authority (R-CL684-1, bar 30): no class graduated" in text
    assert "nearest: class none ELIGIBLE" in text
