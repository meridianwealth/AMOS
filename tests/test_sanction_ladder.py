"""The sanction ladder (R-LAW-4, ledger addendum 943; F121 / CL-448): rungs from
REFUSE rows only, the 14-day window, an explanation lifting rung 1's claim
refusal, a reversal only by Hussain's ruling, and the three routes that act on
it — the claim, the hand, the nightly F91 question — plus the scoreboard."""
from __future__ import annotations

import json

import pytest

from adaptive_apex.governance import assignments as AS
from adaptive_apex.governance import sanction_ladder as LAD
from adaptive_apex.governance import shell_law as SL
from adaptive_apex.health import assignment_health as AH


def _row(n, on, session="S-A", mode="REFUSE", rule="git_stash"):
    return {"kind": "shell_refusal", "id": f"r{n}", "on": on, "at": on + "T10:00:00+00:00",
            "mode": mode, "session": session, "rule": rule}


LEDGER = """## Addendum 9001 — R-X-1 RULED by Hussain: reverse r2 (session amos-assistant; 2026-11-10)

**His ruling, verbatim:** *"yes"*.

SANCTION REVERSED: r2

RULINGS: R-X-1 RULED by Hussain, *"yes"* (reverse the refusal); none self-resolved.

## Addendum 9002 — a build (session S-A; 2026-11-10)

REFUSAL EXPLAINED: r1
REFUSAL EXPLAINED: r3
SANCTION REVERSED: r3

RULINGS: none.

## Addendum 9003 — another build (session S-B; 2026-11-10)

REFUSAL EXPLAINED: r4

RULINGS: none.
"""


# ------------------------------------------------------------ the rungs
@pytest.mark.parametrize("n,rung", [(0, LAD.NONE), (1, 0), (2, 1), (3, 2), (5, 2)])
def test_the_rung_counts_refused_acts_in_the_window(n, rung):
    rows = [_row(k, "2026-11-10") for k in range(n)]
    st = LAD.standing("S-A", rows, on="2026-11-10")
    assert (st.refusals, st.rung) == (n, rung)
    assert st.hands_refused == (rung >= 2)


def test_report_only_rows_and_other_sessions_never_count():
    rows = [_row(1, "2026-11-10", mode="REPORT"), _row(2, "2026-11-10", session="S-B"),
            {"kind": "other", "session": "S-A", "mode": "REFUSE", "on": "2026-11-10"}]
    assert LAD.standing("S-A", rows, on="2026-11-10").rung == LAD.NONE


def test_the_window_is_fourteen_days_ending_on_the_reading_day():
    rows = [_row(1, "2026-10-28"), _row(2, "2026-11-10")]
    assert LAD.standing("S-A", rows, on="2026-11-10").refusals == 2      # day 1 of 14
    assert LAD.standing("S-A", rows, on="2026-11-11").refusals == 1      # day 15: out
    assert LAD.standing("S-A", [_row(3, "2026-11-12")], on="2026-11-10").refusals == 0   # the future


def test_an_explanation_lifts_rung_one_claims_and_keeps_the_rung():
    rows = [_row(1, "2026-11-10"), _row(5, "2026-11-10")]
    st = LAD.standing("S-A", rows, on="2026-11-10", ledger_text=LEDGER)
    assert st.rung == 1 and st.claims_refused and st.unexplained == ["r5"]
    rows = [_row(1, "2026-11-10"), _row(6, "2026-11-10")]
    st = LAD.standing("S-A", rows, on="2026-11-10",
                      ledger_text=LEDGER.replace("REFUSAL EXPLAINED: r3", "REFUSAL EXPLAINED: r6"))
    assert st.rung == 1 and not st.claims_refused


def test_an_explanation_counts_only_in_the_sessions_own_addendum():
    st = LAD.standing("S-A", [_row(4, "2026-11-10"), _row(7, "2026-11-10")], on="2026-11-10",
                      ledger_text=LEDGER)
    assert st.unexplained == ["r4", "r7"]                 # r4 is explained by S-B's addendum only


def test_a_reversal_counts_only_under_hussains_ruling():
    rows = [_row(2, "2026-11-10"), _row(3, "2026-11-10"), _row(8, "2026-11-10")]
    st = LAD.standing("S-A", rows, on="2026-11-10", ledger_text=LEDGER)
    assert st.ids == ["r3", "r8"] and st.rung == 1        # r2 reversed by 9001; r3's self-reversal ignored


def test_the_refusal_words_name_the_rung_and_the_clause():
    st = LAD.standing("S-A", [_row(k, "2026-11-10") for k in range(3)], on="2026-11-10")
    for act in ("claim", "hand"):
        w = LAD.refusal_words(st, act)
        assert LAD.CLAUSE in w and "rung 2" in w


# ------------------------------------------------------------ the record and the routes
def _plant(root, rows):
    p = root / SL.RECORD_REL
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def test_live_standing_reads_the_record_and_skips_the_ledger_when_nothing_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(LAD, "_committed_ledger", lambda root: pytest.fail("the ledger was read"))
    assert LAD.live_standing("S-A", on="2026-11-10", live=tmp_path).rung == LAD.NONE
    assert LAD.live_standings(on="2026-11-10", live=tmp_path) == {}
    assert LAD.live_standing(None, on="2026-11-10", live=tmp_path) is None
    _plant(tmp_path, [_row(1, "2026-11-10"), _row(2, "2026-11-10")])
    monkeypatch.setattr(LAD, "_committed_ledger", lambda root: "")
    assert LAD.live_standing("S-A", on="2026-11-10", live=tmp_path).rung == 1
    assert LAD.live_standings(on="2026-11-10", live=tmp_path)["S-A"].rung == 1


def test_the_hand_is_refused_at_rung_two_naming_the_rung(tmp_path):
    st = LAD.standing("S-A", [_row(k, "2026-11-10") for k in range(3)], on="2026-11-10")
    with pytest.raises(AS.AssignmentRefused, match="rung 2"):
        AS.hand("F1-X", "S-A", by="t", on="2026-11-10", rows=["1"], root=tmp_path, standing=st)
    one = LAD.standing("S-A", [_row(k, "2026-11-10") for k in range(2)], on="2026-11-10")
    AS.hand("F1-X", "S-A", by="t", on="2026-11-10", rows=["1"], root=tmp_path, standing=one)


def test_the_hand_reads_the_record_under_its_root_by_default(tmp_path, monkeypatch):
    monkeypatch.setattr(LAD, "_committed_ledger", lambda root: "")
    _plant(tmp_path, [_row(k, "2026-11-10") for k in range(3)])
    with pytest.raises(AS.AssignmentRefused, match=r"R-LAW-4"):
        AS.hand("F1-X", "S-A", by="t", on="2026-11-10", rows=["1"], root=tmp_path)
    AS.hand("F1-X", "S-B", by="t", on="2026-11-10", rows=["1"], root=tmp_path)


def test_the_scoreboard_gains_refusals_and_rung():
    state = AS.fold([{"event": "handed", "cluster": "F1-X", "session": "S-A", "by": "t",
                      "rows": ["1"], "on": "2026-11-01"}])
    st = {"S-A": LAD.standing("S-A", [_row(1, "2026-11-10")], on="2026-11-10"),
          "S-C": LAD.standing("S-C", [_row(2, "2026-11-10", session="S-C")] * 3, on="2026-11-10")}
    board = AS.scoreboard(state, standings=st)
    assert (board["S-A"]["refusals"], board["S-A"]["rung"]) == (1, 0)
    assert board["S-C"]["rung"] == 2 and board["S-C"]["handed"] == 0
    lines = AS.render_scoreboard(board)
    assert any("refusals 1, rung 0" in x for x in lines)
    assert "rung" not in AS.render_scoreboard(AS.scoreboard(state))[0]


def test_the_nightly_names_a_rung_two_session_with_an_open_hand():
    state = AS.fold([{"event": "handed", "cluster": "F1-X", "session": "S-A", "by": "t", "rows": ["1"],
                      "on": "2026-11-01"},
                     {"event": "handed", "cluster": "F2-Y", "session": "S-B", "by": "t", "rows": ["2"],
                      "on": "2026-11-01"}])
    st = {"S-A": LAD.standing("S-A", [_row(k, "2026-11-10") for k in range(3)], on="2026-11-10"),
          "S-B": LAD.standing("S-B", [_row(9, "2026-11-10", session="S-B")], on="2026-11-10")}
    f = AH.rung_two_holding(state, st)
    assert [(x["kind"], x["cluster"], x["session"]) for x in f] == [("RUNG_TWO_HOLDING", "F1-X", "S-A")]
    assert "RUNG_TWO_HOLDING" in AH.KINDS


def test_the_claim_route_refuses_at_rung_one_until_explained(tmp_path, monkeypatch, capsys):
    from tools import fold_claim as FC
    from adaptive_apex.governance import session_binding as SB
    monkeypatch.setattr(SB, "route_refusal", lambda *a, **k: None)
    monkeypatch.setattr(LAD, "_committed_ledger", lambda root: "")
    monkeypatch.setattr(LAD, "_in_window", lambda day, on: True)
    _plant(tmp_path, [_row(1, "2026-11-10"), _row(2, "2026-11-10")])
    rc = FC.main(["claim", "F1-X", "--session", "S-A", "--file", "x.py", "--no-ruling-check"],
                 repo=str(tmp_path), ledger=str(tmp_path / "claims.jsonl"))
    assert rc == 1 and "rung 1" in capsys.readouterr().out
