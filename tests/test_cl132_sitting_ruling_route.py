"""CL-132 — the rulings sitting routes a fault row by what its `Needs a ruling` cell SAYS, not by a substring.

Every cell below is quoted VERBATIM from the fault log (vault 05-build/open-items.md) as it stood on
2026-10-08, so each test pins a shape the log actually holds. research/R-CL132-sitting-ruling-route.md is the
reasoning; scripts/mc_cl132_sitting_route.py is the gate.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.alerts import rulings as RL  # noqa: E402

CL43 = "no for the record; **YES** later, if budget is allocated by route"
CL128 = "only if the repair moves a verdict (then HALT class 7: a number a decision path newly reads)"
CL34 = "**YES** for budget; no for the build"
CL39 = "**YES** if it is to gate"
CL77 = ("no — BOTH RULED 2026-10-07 (notes under addenda 481 and 495). ~~**YES** (two)~~ *Dated note 2026-10-03:* "
        "the DECAY MODEL (addendum 513, items (a)–(f)) is RATIFIED — Hussain, \"okay good ratified\", ledger note under 513.")
CL44 = ("**YES** *Dated disposition 2026-10-03 (addendum 533):* RULED — two variants per theme per instrument on the "
        "first pass, each a counted trial (deflated family-wise power 55% → 63% at k 2, 28% at k 12); a third only by a "
        "dated ruling naming what it tests; the 9–12-point grids retired as search space. Hussain: \"taking your "
        "recommendation on all\".")
CL76 = ("**YES** (three) *Dated note 2026-10-01 (addendum 476):* all five rulings on this row — (a) the level, (b) the "
        "fabric's thresholds, (c) the seasonality grid, (d) vol_target, (e) the cross-sectional conjunction — were "
        "SELF-RESOLVED under Hussain's delegation of this date (\"do thorough research and solve this ruling yourself\"). "
        "They read as self-resolved until his confirm.")
CL89 = ("**YES** — all five RULED 2026-10-03 *Dated disposition 2026-10-03 (ruling (a)):* RULED — Telegram only. "
        "Rulings (b)–(e) open; proposed values stand until ruled.")
CL59_EVIDENCE = ("Folded as L02 `CR-PIT-REPLAY` (addendum 581): **Ruling 1 (reservation precedes choice) is "
                 "RESOLVED-PROVISIONAL because it is DERIVED from this row's own sentence plus the two records, "
                 "introducing no number. Ruling 2 (the sixteen existing families) has its DEFAULT implemented and "
                 "remains Hussain's**: a contaminated replay is pipeline-and-count evidence, so nothing new is ruled.*")
CL59_WHY = ("**The double-check is a RECORD, then a rule:** every replay carries (a) the window's reservation date, "
            "(b) the family convention's fix date, (c) the map version")

HEADER = ("| ID | Fault | Where | What happens today | Evidence (measured / quoted) | Why it matters | Owner | "
          "Needs a ruling | Register row | Status |\n|---|---|---|---|---|---|---|---|---|---|\n")


def _row(cid, needs, evidence="measured 2026-10-07", why="why", status="OPEN"):
    return f"| **{cid}** | fault | `x.py` | today | {evidence} | {why} | eng | {needs} | — | {status} |\n"


def _vault(tmp_path, rows):
    d = tmp_path / "vault" / "05-build"
    d.mkdir(parents=True)
    (d / "open-items.md").write_text(HEADER + "".join(rows), encoding="utf-8")
    return str(tmp_path / "vault")


def _repo(tmp_path, held=(533, 581)):
    r = tmp_path / "repo"
    r.mkdir()
    (r / "MILESTONE_LEDGER.md").write_text("".join(f"## Addendum {n} — x\n\nbody\n\n" for n in held), encoding="utf-8")
    return str(r)


@pytest.mark.parametrize("cell, cls", [
    (CL43, RL.CONDITIONAL),          # a `no` cell whose YES is conditional: watched, never asked
    (CL128, RL.CONDITIONAL),         # a conditional phrased WITHOUT the word: the old reader could not see it
    (CL34, RL.OWED),                 # a scoped YES is still owed (the lead governs)
    (CL39, RL.OWED),                 # "**YES** if it is to gate": the lead governs; whether it gates is his
    (CL77, RL.NOT_OWED),             # the only YES is struck — struck text is not the claim
    (CL44, RL.RULED),                # his dated ruling sits in the cell itself (R2)
    (CL76, RL.PROVISIONAL),          # self-resolved: stays asked, as before — CL-105 is his ruling
    (CL89, RL.OWED),                 # the newest disposition says rulings are still open
    ("no", RL.NOT_OWED),
    ("**YES**", RL.OWED),
    ("see the register", RL.UNREADABLE),
    ("—", RL.UNREADABLE),
])
def test_each_shape_the_log_holds_is_read_by_its_structure(cell, cls):
    assert RL.ruling_cell(cell)[0] == cls


@pytest.mark.parametrize("opener", ["only if", "only when", "if", "when", "once", "unless", "after"])
def test_every_leading_condition_is_watched_not_read_as_unreadable(opener):
    # the break test found "only when" read as UNREADABLE (asked) before the lead pattern was widened
    assert RL.ruling_cell(f"{opener} the repair moves a verdict")[0] == RL.CONDITIONAL


def test_the_newest_disposition_governs_not_the_first():
    cell = ("**YES** *Dated note 2026-10-01:* all three SELF-RESOLVED under delegation "
            "*Dated disposition 2026-10-05 (addendum 533):* RULED — the value. Hussain: \"confirm\"")
    assert RL.ruling_cell(cell)[0] == RL.RULED
    flipped = ("**YES** *Dated disposition 2026-10-01 (addendum 533):* RULED — the value "
               "*Dated note 2026-10-05:* re-opened as SELF-RESOLVED pending his confirm")
    assert RL.ruling_cell(flipped)[0] == RL.PROVISIONAL


def test_the_queue_asks_what_is_owed_and_nothing_the_record_says_is_not(tmp_path):
    vault = _vault(tmp_path, [_row("CL-43", CL43), _row("CL-128", CL128), _row("CL-34", CL34), _row("CL-39", CL39),
                              _row("CL-77", CL77), _row("CL-44", CL44), _row("CL-76", CL76),
                              _row("CL-90", "see the register"), _row("CL-91", "**YES**", status="FIXED 2026-10-05")])
    ids = {it.id for it in RL._fault_log_items(vault, {}, _repo(tmp_path))}
    assert ids == {"CL-34", "CL-39", "CL-76", "CL-90"}
    watched = {r["id"] for r in RL.conditional_watch(vault)}
    assert watched == {"CL-43", "CL-128"}


def test_a_ruled_cell_retires_only_when_the_ledger_holds_its_addendum(tmp_path):
    vault = _vault(tmp_path, [_row("CL-44", CL44)])
    assert [it.id for it in RL._fault_log_items(vault, {}, _repo(tmp_path, held=(533,)))] == []
    (tmp_path / "other").mkdir()
    asked = RL._fault_log_items(vault, {}, _repo(tmp_path / "other", held=(600,)))
    assert [it.id for it in asked] == ["CL-44"]            # the vault says RULED; the ledger does not: still asked


def test_the_evidence_column_does_not_retire_a_ruling_that_remains_his(tmp_path):
    vault = _vault(tmp_path, [_row("CL-59", "**YES**", evidence=CL59_EVIDENCE, why=CL59_WHY)])
    assert [it.id for it in RL._fault_log_items(vault, {}, _repo(tmp_path))] == ["CL-59"]


def test_the_evidence_column_still_retires_a_dated_ratification_of_all(tmp_path):
    vault = _vault(tmp_path, [_row("CL-02", "**YES**", evidence="*Dated disposition 2026-10-03: RATIFIED R1-R5 all taken*")])
    assert RL._fault_log_items(vault, {}, _repo(tmp_path)) == []


def test_lowercase_prose_never_retires_and_columns_are_read_apart(tmp_path):
    vault = _vault(tmp_path, [_row("CL-60", "**YES**", evidence="2026-10-07: nothing new is ruled.",
                                   why="(a) the window's date, (b) the convention's date — all of them")])
    assert [it.id for it in RL._fault_log_items(vault, {}, _repo(tmp_path))] == ["CL-60"]


def test_an_owed_clause_in_a_no_cell_is_what_the_brief_says_he_is_asked(tmp_path):
    vault = _vault(tmp_path, [_row("CL-70", "no for the core; **YES** for the quarantine hand-trade")])
    it = RL._fault_log_items(vault, {}, _repo(tmp_path))[0]
    assert it.waits_on.startswith("for the quarantine hand-trade")


def test_an_unreadable_cell_is_asked_and_says_why(tmp_path):
    vault = _vault(tmp_path, [_row("CL-90", "see the register")])
    it = RL._fault_log_items(vault, {}, _repo(tmp_path))[0]
    assert "cannot be read" in it.waits_on


def test_the_tickets_tool_prints_the_conditional_watch(tmp_path):
    vault = _vault(tmp_path, [_row("CL-43", CL43), _row("CL-128", CL128), _row("CL-34", CL34)])
    env = {**__import__("os").environ, "PYTHONIOENCODING": "utf-8"}
    code = ("import sys; sys.argv=['x']; sys.path.insert(0, r'%s'); import tools.rulings_tickets as T; "
            "import adaptive_apex.alerts.rulings as RL; RL.DEFAULT_VAULT=r'%s'; T.main([])" % (REPO, vault))
    out = subprocess.run([sys.executable, "-c", code], cwd=str(REPO), capture_output=True, text=True, env=env,
                         encoding="utf-8").stdout
    assert "conditional rulings WATCHED, not asked (2)" in out and "CL-43" in out and "CL-128" in out
    # ~~assert "CL-34" not in out.split("WATCHED")[1]~~ - repaired 2026-10-20 (CL-354, prod-07): that
    # read the text up to the SECOND "WATCHED", which spans the prose audit of the LIVE ledger, and
    # tested the id as a bare substring, so addendum 824's mention of CL-345 turned it red. The claim it
    # makes is unchanged: the planted CL-34 row is not in the conditional watch.
    assert re.search(r"\bCL-34\b", _watch_block(out)) is None


def _watch_block(out: str) -> str:
    """The conditional-watch listing alone: the lines after its heading, up to the first blank line."""
    lines = out.split("\n")
    i = next(k for k, line in enumerate(lines) if line.startswith("conditional rulings WATCHED"))
    block = []
    for line in lines[i + 1:]:
        if not line.strip():
            break
        block.append(line)
    return "\n".join(block)


def test_the_conditional_watch_check_still_catches_a_watched_cl34(tmp_path):
    """CL-354's plant: the repaired check must still fire when CL-34 IS watched (its cell planted in
    CL-43's conditional form), and must not fire on a CL-345 named outside the watch block."""
    vault = _vault(tmp_path, [_row("CL-43", CL43), _row("CL-128", CL128), _row("CL-34", CL43)])
    env = {**__import__("os").environ, "PYTHONIOENCODING": "utf-8"}
    code = ("import sys; sys.argv=['x']; sys.path.insert(0, r'%s'); import tools.rulings_tickets as T; "
            "import adaptive_apex.alerts.rulings as RL; RL.DEFAULT_VAULT=r'%s'; T.main([])" % (REPO, vault))
    out = subprocess.run([sys.executable, "-c", code], cwd=str(REPO), capture_output=True, text=True, env=env,
                         encoding="utf-8").stdout
    assert re.search(r"\bCL-34\b", _watch_block(out))
    noise = "conditional rulings WATCHED, not asked (1):\n  CL-43: x\n\nOWED IN PROSE (1)\n  ADD-1.p1: CL-345 named\n"
    assert re.search(r"\bCL-34\b", _watch_block(noise)) is None


def test_the_gate_lists_a_row_logged_after_its_labelling_and_never_scores_it(tmp_path, monkeypatch):
    """The real leg's truth table covers CL-01..CL-135. A later OWED row (CL-140's shape) must read
    UNLABELLED, not as a misroute of a reader that routed it correctly (dated note under addendum 635).
    ~~out["n"] == 1~~ - since CL-460 (2026-11-03) the leg scores each label set on its OWN pinned inputs,
    so its n is the set's and no row of the live log is scored; the claim is unchanged."""
    G = _gate()
    sets = _pin(monkeypatch, tmp_path, [_row("CL-11", "**YES** — the gap raise")], queued={"CL-11"})
    vault = _vault(tmp_path, [_row("CL-11", "**YES** — the gap raise"), _row("CL-200", "**YES** — a later ruling")])
    out = G.l2(vault, _repo(tmp_path), label_vault=sets, tmp=tmp_path / "pins")
    assert out["unlabelled"] == {"CL-200": RL.OWED}
    assert out["wrongly_asked"] == 0 and out["n"] == 1 and out["drifted"] == {}


# ------------------------------------------------- CL-460: the label sets are pinned --

def _gate():
    sys.path.insert(0, str(REPO / "scripts"))
    import mc_cl132_sitting_route as G
    return G


def _git(cwd, *args):
    from adaptive_apex.governance import git_env
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.autocrlf=false",
                           "-c", "commit.gpgsign=false", *args], cwd=str(cwd), check=True, capture_output=True,
                          text=True, env=git_env.scratch_env(cwd)).stdout


def _pin(monkeypatch, tmp_path, rows, queued=(), watched=(), ledger_max=600, through=135):
    """A scratch vault repository holding `rows` in one commit, and LABEL_SETS replaced by ONE set pinned
    to it. Returns the scratch vault's path, the label vault the gate reads its sets from."""
    G = _gate()
    lv = tmp_path / "label_vault"
    (lv / "05-build").mkdir(parents=True)
    (lv / "05-build" / "open-items.md").write_text(HEADER + "".join(rows), encoding="utf-8")
    _git(lv, "init", "-q")
    _git(lv, "add", "05-build/open-items.md")
    _git(lv, "commit", "-q", "-m", "label")
    sha = _git(lv, "rev-parse", "HEAD").strip()
    monkeypatch.setattr(G, "LABEL_SETS", ({"id": "T1", "vault_commit": sha, "ledger_max": ledger_max,
                                           "through": through, "queued": frozenset(queued),
                                           "watched": frozenset(watched)},))
    return str(lv)


def test_a_ruling_recorded_after_the_labelling_never_reads_as_a_misroute(tmp_path, monkeypatch):
    """CL-460's own failure: CL-105 was labelled queued on 2026-10-08, Hussain ruled it (addendum 718), and
    the writer recorded RULED in its cell. Scored on the live log, the correct reader read as HIDING an
    owed ruling. Pinned, the label is scored on the text it judged, and the live change is LISTED."""
    from adaptive_apex.governance import ruling_record as RR
    G = _gate()
    cell = "**YES** — whether provisionals enter the sitting"
    sets = _pin(monkeypatch, tmp_path, [_row("CL-105", cell)], queued={"CL-105"})
    ruled = RR.build_cell(cell, addendum=581, quote="okay so provisional rulings ... write it off",
                          on="2026-10-15", by="adaptive-apex-oneclick-prod-07")
    live, repo = _vault(tmp_path, [_row("CL-105", ruled)]), _repo(tmp_path)
    out = G.l2(live, repo, label_vault=sets, tmp=tmp_path / "pins")
    assert (out["n"], out["wrongly_asked"], out["wrongly_hidden"], out["watch_missed"]) == (1, 0, 0, 0)
    assert out["drifted"] == {"CL-105": RL.RULED}
    # the twin: the gate as it stood scores the live log against the frozen label and reads a misroute
    truth = {"CL-105": "queued"}
    assert G.score(live, repo, truth)["wrongly_hidden"] == 1


def test_the_pinned_leg_still_catches_a_reader_that_misroutes_its_own_inputs(tmp_path, monkeypatch):
    """Pinning must not blind the leg: the old substring route, run on the pinned text, still asks a
    ruling the cell says is not owed (CL-43's shape) and still misses the watched one."""
    G = _gate()
    sets = _pin(monkeypatch, tmp_path, [_row("CL-43", CL43), _row("CL-128", CL128)], watched={"CL-43", "CL-128"})
    vault, repo = _vault(tmp_path, []), _repo(tmp_path)
    clean = G.l2(vault, repo, label_vault=sets, tmp=tmp_path / "pins")
    assert clean["n"] == 2 and not G._bad(clean)
    with G._with(**G.PLANTS["old_substring_route"]):
        red = G.l2(vault, repo, label_vault=sets, tmp=tmp_path / "pins2")
    assert red["wrongly_asked"] == 1 and red["examples"] == ["T1:CL-43"]
    with G._with(**G.PLANTS["condition_read_as_no"]):
        red = G.l2(vault, repo, label_vault=sets, tmp=tmp_path / "pins3")
    assert red["watch_missed"] == 1


def test_a_label_set_the_vault_cannot_show_reads_unmeasured_and_scores_nothing(tmp_path, monkeypatch):
    G = _gate()
    sets = _pin(monkeypatch, tmp_path, [_row("CL-11", "**YES**")], queued={"CL-11"})
    monkeypatch.setattr(G, "LABEL_SETS", ({**G.LABEL_SETS[0], "vault_commit": "0" * 40},))
    out = G.l2(_vault(tmp_path, [_row("CL-11", "**YES**")]), _repo(tmp_path), label_vault=sets,
               tmp=tmp_path / "pins")
    assert list(out["unmeasured"]) == ["T1"] and out["n"] == 0 and out["sets"] == {}


def test_a_set_cuts_the_ledger_at_its_own_newest_addendum(tmp_path, monkeypatch):
    """A RULED cell citing an addendum the ledger did NOT hold when the set was labelled stays asked in
    that set, however far the live ledger has grown since: the set's ledger is cut at its own max."""
    G = _gate()
    sets = _pin(monkeypatch, tmp_path, [_row("CL-44", CL44)], queued={"CL-44"}, ledger_max=500)
    out = G.l2(_vault(tmp_path, []), _repo(tmp_path, held=(533, 581)), label_vault=sets, tmp=tmp_path / "pins")
    assert out["n"] == 1 and not G._bad(out)


def test_the_label_sets_are_append_only_and_each_names_its_inputs():
    G = _gate()
    ids = [ls["id"] for ls in G.LABEL_SETS]
    assert ids[:2] == ["LS1", "LS2"] and len(set(ids)) == len(ids)
    ls1 = G.LABEL_SETS[0]
    assert ls1["queued"] == frozenset(G.REAL_QUEUED) and ls1["watched"] == frozenset(G.REAL_WATCHED)
    assert ls1["through"] == G.LABELLED_THROUGH == 135
    for ls in G.LABEL_SETS:
        assert re.fullmatch(r"[0-9a-f]{40}", ls["vault_commit"]) and ls["ledger_max"] > 0
        assert not (ls["queued"] & ls["watched"]) and ls["basis"] and ls["labelled_on"]
