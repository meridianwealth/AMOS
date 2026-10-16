"""CL-231 — a RULINGS cue before a colon governs every "; "-separated item of its series.

Before 2026-10-15 `adaptive_apex/alerts/rulings.py` split a RULINGS paragraph at ". " AND at "; " and read
each piece for its own cue, so addendum 678's *"Raised for Hussain: whether ... TIME leg ...; whether a
replayed creation-time limit may stand in for the 8 strategies with none recorded."* read OWED / SILENT
and the second question reached no sitting; the same paragraph's *"the units it made owed are aligned
here ... (engineering's, per that note)"* read OWED on the word "owed" and was joined to the raise.
research/R-CL231-series-scope.md is the reasoning; scripts/mc_cl231_series_scope.py is the gate. No
model is called.
"""
from __future__ import annotations

import json
import os
import re

import pytest

from adaptive_apex.alerts import rulings as RL
from adaptive_apex.alerts import rules as AR

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIVE_LEDGER = os.path.join(REPO, "MILESTONE_LEDGER.md")
TRUTH_ESET = os.path.join(REPO, "artifacts", "cl231_series_scope", "truth_eset.json")

FAULTS = """# register

| Seq | id | What | Owner | Tier | Workstream | Milestone | Blocked on | Done when | Status |
|---|---|---|---|---|---|---|---|---|---|
| G01 | CP-ONE | a build | engineering | 2 | cost | M14 | — | tests pass | OPEN |

| ID | Fault | Where | What happens today | Evidence | Why it matters/proposal | Owner | Needs a ruling | Register row | Status |
|---|---|---|---|---|---|---|---|---|---|
| **CL-65** | Figures | `y.py` | open | measured | none | eng | no | — | OPEN |
"""

SERIES_678 = ("Raised for Hussain: whether R-CL-16's triple-penance TIME leg is dropped, re-scaled or kept as a "
              "shadow at the forward stage (it fails the ruled 5% size: 0.052-0.063); whether a replayed "
              "creation-time limit may stand in for the 8 strategies with none recorded. RULED, not by this "
              "addendum: CL-172 with CL-199 (Hussain \"yes\", addendum 665's dated note) makes R-F50-4 ruled; the "
              "units it made owed are aligned here to a compounded fraction (engineering's, per that note).")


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


def _owed(paragraph):
    return [(r.label, r.text) for r in RL.ledger_raises(paragraph) if r.kind == "OWED"]


# ---------------------------------------------------------------- the defect, both halves --

def test_678s_second_question_is_its_own_owed_item_under_the_heads_words():
    owed = _owed(SERIES_678)
    assert [lbl for lbl, _ in owed] == ["", "s2"]
    assert owed[0][1].startswith("Raised for Hussain: whether R-CL-16's triple-penance TIME leg")
    assert owed[1][1] == ("Raised for Hussain: whether a replayed creation-time limit may stand in for the 8 "
                          "strategies with none recorded.")


def test_678s_engineering_clause_is_not_his_and_is_not_joined_to_the_raise():
    assert RL.ruling_sentence("the units it made owed are aligned here to a compounded fraction (engineering's, "
                              "per that note).") == "NOT_HIS"
    assert "engineering's" not in _owed(SERIES_678)[0][1]


def test_the_sitting_carries_the_second_question_as_add_n_s2_and_a_note_naming_it_retires_only_it(tmp_path):
    led = _add(678, SERIES_678)
    repo, vault = _estate(tmp_path, led)
    ids = _ids(repo, vault)
    assert {"ADD-678", "ADD-678.s2"} <= set(ids)
    assert "replayed creation-time limit" in ids["ADD-678.s2"].waits_on
    assert "replayed" not in ids["ADD-678"].waits_on
    (tmp_path / "repo" / "MILESTONE_LEDGER.md").write_text(
        led + '\n*Dated note 2026-10-15 — ADD-678.s2 RULED: "yes recreate".*\n', encoding="utf-8")
    ids = _ids(repo, vault)
    assert "ADD-678.s2" not in ids and "ADD-678" in ids


# ---------------------------------------------------------------- the convention's edges --

def test_a_series_of_three_is_three_decisions_and_the_head_keeps_its_first_clause():
    owed = _owed("Asked: approve the banner; set the canary share (5); whether the floor binds.")
    assert [lbl for lbl, _ in owed] == ["", "s2", "s3"]
    assert owed[0][1] == "Asked: approve the banner"
    assert owed[2][1] == "Asked: whether the floor binds."


def test_a_semicolon_inside_brackets_is_inside_its_item():
    owed = _owed("Raised for Hussain: the ratchet bars (0.5 down on 10 rated; 0.9 up over two windows on 20); "
                 "the ack-SLO of 7 days.")
    assert [lbl for lbl, _ in owed] == ["", "s2"]
    assert owed[0][1] == "Raised for Hussain: the ratchet bars (0.5 down on 10 rated; 0.9 up over two windows on 20)"


def test_an_enumerated_series_keeps_the_records_own_labels_never_s_labels():
    owed = _owed("Raised, none resolved: (a) the window; (b) the ack-SLO of 7 days (a priori); (c) the brief.")
    assert [lbl for lbl, _ in owed] == ["a", "b", "c"]


def test_a_dash_does_not_open_a_series():
    owed = _owed("three prepared for Hussain, none resolved by this act — CL-02 retire the door; CL-03 the "
                 "stale-share bound; CL-65 the SESOI.")
    assert [lbl for lbl, _ in owed] == [""]


def test_a_negated_head_never_opens_a_series():
    assert _owed("none raised: the window; the ack-SLO.") == []
    assert _owed("neither raised; the shape was his instruction.") == []


def test_the_series_ends_with_its_sentence():
    owed = _owed("Raised for Hussain: the window; the ack-SLO. The route was already ruled; this read it.")
    assert [lbl for lbl, _ in owed] == ["", "s2"]


def test_a_provisional_head_opens_no_series():
    owed = RL.ledger_raises("This changes behaviour, so it is raised for his confirm: R-F53-1; R-F53-2.")
    assert [r.kind for r in owed] == ["PROVISIONAL"]


def test_the_prose_audits_split_is_unchanged_at_every_semicolon():
    para = "Raised for Hussain: the window (a; b); the ack-SLO."
    assert RL._sentences(para) == ["Raised for Hussain: the window (a", "b)", "the ack-SLO."]
    assert [c for c, _ in RL._clauses(para)] == ["Raised for Hussain: the window (a; b)", "the ack-SLO."]


def test_the_newest_addendum_alert_names_both_questions(tmp_path):
    repo, _ = _estate(tmp_path, _add(678, SERIES_678))
    cands, _diags = AR.ruling_raised(repo)
    assert len(cands) == 1 and any("replayed creation-time limit" in ln for ln in cands[0].lines)


# ---------------------------------------------------------------- the live record --

@pytest.mark.skipif(not os.path.exists(LIVE_LEDGER), reason="live ledger")
def test_the_live_678_paragraph_reads_two_owed_decisions():
    text = open(LIVE_LEDGER, encoding="utf-8", errors="replace").read()
    parts = re.split(r"^## Addendum (\d+)", text, flags=re.M)
    body = parts[parts.index("678") + 1]
    assert [lbl for lbl, _ in _owed(RL.rulings_paragraph(body))] == ["", "s2"]


@pytest.mark.skipif(not os.path.exists(TRUTH_ESET), reason="the blind labels")
def test_the_blind_labels_are_exact_substrings_of_their_paragraphs_and_678_has_two():
    truth = json.load(open(TRUTH_ESET, encoding="utf-8"))
    by = {r["addendum"]: r for r in truth}
    assert len(by[678]["owed"]) == 2
    text = open(LIVE_LEDGER, encoding="utf-8", errors="replace").read()
    parts = re.split(r"^## Addendum (\d+)", text, flags=re.M)
    paras = {}
    for i in range(1, len(parts) - 1, 2):
        paras.setdefault(int(parts[i]), RL.rulings_paragraph(parts[i + 1]))
    for r in truth:
        for q in r["owed"]:
            assert q["quote"] in paras[r["addendum"]], (r["addendum"], q["quote"])
