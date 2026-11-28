"""CL-703 (F35-SITTING-RULING-ROUTE): a ruling that defers a row's question to a named later occasion read as
RULED, so the row's cluster was build-ready and the dispatcher handed it.

The ledger sentence and the register cell are quoted VERBATIM from the record (addendum 1060's RULINGS line;
CL-221's Needs-a-ruling cell at vault 55e0a4f). research/R-CL703-deferred-to-occasion.md is the reasoning.

The mechanism: a fourth state on the record, DEFERRED, "ruled, and the question held to a named occasion".
It is not asked now (an R2 re-ask), it is not handed for build or research (his hand was stood down), and it
is WATCHED with its occasion so the assistant raises it when the occasion comes.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.alerts import rulings as RL  # noqa: E402
from adaptive_apex.governance import dispatcher as D  # noqa: E402
from adaptive_apex.governance import ruling_record as RR  # noqa: E402

R1060 = ("RULINGS: CL-221 RULED by Hussain, *\"yes\"* (R-CL221-1: the traded scope is spot only in every instrument "
         "class, futures contracts outside it, the gate's refusal of the future type governing in effect, the futures "
         "eligibility question raised again by the assistant once the first strategies are promoted to T2 and Stage 1 "
         "is exited, prod-7a's futures research hand stood down); none self-resolved.")
CL221 = ("**YES** — which owner governs futures: R-CL-21's conditional eligibility, the gate's type refusal, or SS-20 "
         "*Dated note 2026-11-04 (Hussain, via amos-assistant):* RULED (ledger addendum 1060): \"yes\".")
OCCASION = "the futures eligibility question, once the first strategies are promoted to T2 and Stage 1 is exited"
CL221_DEFERRED = CL221 + (" *Dated note 2026-11-04 (Hussain, via A9):* RULED (ledger addendum 1060): \"yes\"; "
                          f"DEFERRED to an occasion: {OCCASION}.")
CL500_FORM = ("RULINGS: CL-246 RULED by Hussain, *\"yes\"* (measure first with the refined scope; the fake and catch bars "
              "set by him after reading it); none self-resolved.")
PLAIN = "RULINGS: CL-9 RULED by Hussain, *\"yes\"* (option B, the wire and the check); none self-resolved."
CL9 = "**YES** — option A or B *Dated note 2026-11-04 (Hussain, via amos-assistant):* RULED (ledger addendum 1061): \"yes\"."

HEADER = ("| ID | Fault | Where | What happens today | Evidence (measured / quoted) | Why it matters | Owner | "
          "Needs a ruling | Register row | Status |\n|---|---|---|---|---|---|---|---|---|---|\n")


def _row(cid, needs, status="OPEN"):
    return f"| **{cid}** | fault | `x.py` | today | measured 2026-11-13 | why | eng | {needs} | — | {status} |\n"


def _vault(tmp_path, rows):
    d = tmp_path / "vault" / "05-build"
    d.mkdir(parents=True)
    (d / "open-items.md").write_text(HEADER + "".join(rows), encoding="utf-8")
    return str(tmp_path / "vault")


def _repo(tmp_path, blocks):
    r = tmp_path / "repo"
    r.mkdir()
    text = "".join(f"## Addendum {n} — x\n\nbody\n\n{line}\n\n" for n, line in blocks)
    (r / "MILESTONE_LEDGER.md").write_text(text, encoding="utf-8")
    return str(r)


# ------------------------------------------------------------- the plant and its twin --

def test_plant_occasion_deferral_recorded_whole_is_named(tmp_path):
    """RED on 309cf184: 1060's 'raised again by the assistant once ...' is a deferral `_DEFERRED` did not know,
    so a cell recording the row RULED whole was on no list."""
    vault = _vault(tmp_path, [_row("CL-221", CL221)])
    repo = _repo(tmp_path, [(1060, R1060)])
    gaps = RL.record_gaps(repo, vault)
    assert [(g["id"], g["kind"], g["addendum"]) for g in gaps] == [("CL-221", RL.DEFERRED_RECORDED_WHOLE, 1060)]


def test_twin_whole_ruling_without_deferral_is_not_named(tmp_path):
    """GREEN twin on the same path: a whole ruling with no deferral stays RULED and off every gap list."""
    vault = _vault(tmp_path, [_row("CL-9", CL9)])
    repo = _repo(tmp_path, [(1061, PLAIN)])
    assert RL.record_gaps(repo, vault) == []
    assert RL.routing(vault)[0]["class"] == RL.RULED


def test_plant_deferred_cluster_is_never_handed():
    """RED on 309cf184 (no state, so the cluster was handed): a cluster whose every open row is DEFERRED is
    skipped by the dispatcher, for build AND for research, naming the occasion."""
    batch = D.Batch(batch_id="B-1", on="2026-11-13", clusters=("F71", "F72"), quote="q", by="x")
    pick = D.pick_next(batch, [["F71", "F72"]], blocked={}, finished=(), held={}, known={"F71", "F72"},
                       deferred={"F71": ["CL-221"]})
    assert pick.cluster == "F72"
    assert any(k == "F71" and "DEFERRED" in why for k, why in pick.skipped)
    only = D.pick_next(D.Batch(batch_id="B-1", on="2026-11-13", clusters=("F71",), quote="q", by="x"), [["F71"]],
                       blocked={"F71": ["CL-221"]}, finished=(), held={}, known={"F71"},
                       deferred={"F71": ["CL-221"]})
    assert only.cluster is None                   # not even research: his hand was stood down


def test_twin_undeferred_cluster_is_handed():
    batch = D.Batch(batch_id="B-1", on="2026-11-13", clusters=("F71",), quote="q", by="x")
    assert D.pick_next(batch, [["F71"]], blocked={}, finished=(), held={}, known={"F71"},
                       deferred={}).cluster == "F71"


# ------------------------------------------------------------------ the state itself --

def test_deferred_cell_reads_deferred_and_is_watched_not_asked(tmp_path):
    assert RL.ruling_cell(CL221_DEFERRED)[0] == RL.DEFERRED
    assert RL.DEFERRED not in RL.QUEUED_CLASSES                       # R2: a deferred question is not re-asked
    vault = _vault(tmp_path, [_row("CL-221", CL221_DEFERRED), _row("CL-9", CL9)])
    w = RL.deferred_watch(vault)
    assert [r["id"] for r in w] == ["CL-221"] and "Stage 1" in w[0]["occasion"]
    repo = _repo(tmp_path, [(1060, R1060), (1061, PLAIN)])
    assert RL.record_gaps(repo, vault) == []                         # the two owners now agree


def test_still_open_beats_deferral():
    """A part owed NOW is asked now; a deferral never hides it."""
    cell = CL221 + (" *Dated note 2026-11-05 (Hussain, via x):* RULED (ledger addendum 1070): \"yes\"; link 2 "
                    "still open; DEFERRED to an occasion: Stage 1 exit.")
    assert RL.ruling_cell(cell)[0] == RL.OWED


def test_deferred_rows_and_clusters():
    cl = [type("C", (), {"key": "F71", "rows": ("221",)})(), type("C", (), {"key": "F9", "rows": ("9", "221")})()]
    out = D.deferred_clusters(cl, live={"221", "9"}, deferred_ids={"CL-221"},
                              open_in=lambda c, live: [r for r in c.rows if r in live])
    assert out == {"F71": ["CL-221"]}                                # a mixed cluster is handed; F71 is held


def test_occasion_form_matches_only_1060_and_the_cl500_form_still_matches():
    assert set(RR.deferred_rulings("## Addendum 1060 — x\n\n" + R1060 + "\n")) == {"CL-221"}
    assert set(RR.deferred_rulings("## Addendum 1006 — x\n\n" + CL500_FORM + "\n")) == {"CL-246"}
    assert RR.deferred_rulings("## Addendum 1061 — x\n\n" + PLAIN + "\n") == {}
    neg = ("RULINGS: CL-5 RULED by Hussain, *\"yes\"* (the question is not raised again once Stage 1 is exited); "
           "none self-resolved.")
    assert RR.deferred_rulings("## Addendum 1062 — x\n\n" + neg + "\n") == {}


# --------------------------------------------------------------------- the record route --

def test_build_cell_writes_the_deferred_form_and_is_idempotent():
    after = RR.build_cell(CL221, addendum=1060, quote="yes", on="2026-11-04", by="A9", deferred_to=OCCASION)
    assert RL.ruling_cell(after)[0] == RL.DEFERRED and OCCASION in after
    assert RR.build_cell(after, addendum=1060, quote="yes", on="2026-11-04", by="A9",
                         deferred_to=OCCASION) == after


def test_plan_refusal_names_the_deferred_route(tmp_path):
    vault = _vault(tmp_path, [_row("CL-221", "**YES** — which owner governs futures")])
    repo = _repo(tmp_path, [(1060, R1060)])
    with pytest.raises(RR.RulingRefused, match="--deferred-to"):
        RR.plan(repo, vault, 1060, ["CL-221"], on="2026-11-04", by="A9", wc_text=None
                )


# --------------------------------------------------------------------- the claim route --

def _claim_world(tmp_path, monkeypatch):
    from tools import fold_claim as TOOL
    from tools import fold_clusters as FC
    from adaptive_apex.governance import session_binding as SB
    from adaptive_apex.governance import sanction_ladder as LAD

    class C:
        key = "F71-PERMISSION-OWNERS-DISAGREE"
        alone = False
        rows = ("221",)
    monkeypatch.setattr(SB, "route_refusal", lambda *a, **k: None)
    monkeypatch.setattr(LAD, "live_standing", lambda *a, **k: None)
    monkeypatch.setattr(TOOL, "_cluster", lambda key: C)
    monkeypatch.setattr(TOOL.SC, "rev", lambda *a, **k: "f" * 40)
    monkeypatch.setattr(FC, "ruling_blocked", lambda q, live=None: {})
    monkeypatch.setattr(FC, "open_rows", lambda *a, **k: {"221"})
    monkeypatch.setattr(FC, "open_in", lambda c, live=None: tuple(r for r in c.rows if r in live))
    led = tmp_path / "claims.jsonl"
    led.write_text("", encoding="utf-8")
    return TOOL, str(led)


def test_plant_claim_refused_on_a_deferred_cluster(tmp_path, monkeypatch, capsys):
    TOOL, led = _claim_world(tmp_path, monkeypatch)
    rc = TOOL.main(["claim", "F71-PERMISSION-OWNERS-DISAGREE", "--session", "s", "--file", "a.py"],
                   repo=str(tmp_path), ledger=led, queue_ids=set(), deferred_ids={"CL-221"})
    out = capsys.readouterr().out
    assert rc == 1 and "DEFERRED to an occasion" in out, out


def test_twin_claim_granted_when_nothing_is_deferred(tmp_path, monkeypatch, capsys):
    TOOL, led = _claim_world(tmp_path, monkeypatch)
    rc = TOOL.main(["claim", "F71-PERMISSION-OWNERS-DISAGREE", "--session", "s", "--file", "a.py"],
                   repo=str(tmp_path), ledger=led, queue_ids=set(), deferred_ids=set())
    out = capsys.readouterr().out
    assert rc == 0 and "DEFERRED" not in out, out


def test_deferred_to_refused_when_his_ruling_defers_nothing(tmp_path):
    """A row is held from the dispatcher only on his ruling's own words, never on a session's say-so."""
    vault = _vault(tmp_path, [_row("CL-9", "**YES** — option A or B")])
    repo = _repo(tmp_path, [(1061, PLAIN)])
    with pytest.raises(RR.RulingRefused, match="defers nothing"):
        RR.plan(repo, vault, 1061, ["CL-9"], on="2026-11-04", by="A9", deferred_to="Stage 1 exit")
    with pytest.raises(RR.RulingRefused, match="one or the other"):
        RR.plan(repo, vault, 1061, ["CL-9"], on="2026-11-04", by="A9", deferred_to="x", still_open="y")
