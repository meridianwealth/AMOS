"""F272 / CL-1550 (R-CL1550-1, PROVISIONAL) — the provisional admission keeps a build by what it TOUCHES: the rows
still OPEN (a built, fold-noted row no longer keeps its cluster, CL-1626's reading, pinned here on the admission)
and the build's declared reach (claimed files and the cluster's files) on the kept paths.
Research: research/R-CL1550-1-kept-kinds-over-open-rows.md (gate scripts/mc_cl1550_kept_rows.py).

PLANTS fail on the code at db7af5ba (no reach is read); TWINS pass before and after. Every world is planted.
"""
from __future__ import annotations

from types import SimpleNamespace

from adaptive_apex.governance import fold_claims as FCL
from adaptive_apex.governance import provisional_build as PB

KEY = "F99-PLANTED"
NOTE = "research/R-CL1550-planted.md"
KEPT_FILE = "adaptive_apex/runtime/sizing_engine.py"
PLAIN = "tools/report_printer.py"
CELLS = ["| **CL-901** ", "**[GOVERNANCE]** a planted fault", "w", "t", "e", "why", "eng", "no", "—", "OPEN"]
KW = dict(text_of=lambda p: "CL-901 step 1", ready=lambda p: (True, []), clears={}, claimant="s")


def _kept(adm):
    return any("three kinds Hussain kept" in w for w in adm.refusals)


# ------------------------------------------------------------------------------- the library: declared reach --

def test_plant_a_self_resolved_build_whose_reach_names_kept_code_is_kept():
    adm = PB.admit_self_resolved(KEY, {"CL-901": list(CELLS)}, [NOTE], touched=[KEPT_FILE], **KW)
    assert not adm.admitted and _kept(adm), adm.refusals
    assert any("runtime/sizing" in w and KEPT_FILE in w for w in adm.refusals), adm.refusals


def test_plant_a_ruling_held_build_whose_reach_names_kept_code_is_kept():
    adm = PB.admit(KEY, ["CL-901"], {"CL-901": list(CELLS)}, [NOTE], touched=[f"{KEPT_FILE}::size"], **KW)
    assert not adm.admitted and _kept(adm), adm.refusals


def test_twin_a_reach_off_the_kept_paths_is_admitted():
    adm = PB.admit_self_resolved(KEY, {"CL-901": list(CELLS)}, [NOTE], **KW)
    assert adm.admitted, adm.refusals


def test_plant_reach_keeps_reads_only_the_kept_paths():
    assert PB.reach_keeps([PLAIN, "tools/fold_claim.py::claim", ""]) == []
    assert PB.reach_keeps([KEPT_FILE]) == [f"the build's declared reach names kept code ({KEPT_FILE}: runtime/sizing)"]


def test_pin_a_reach_keep_is_structure_and_no_clear_lifts_it():
    sha = PB.cells_sha(CELLS)
    clears = {"CL-901": [{"row": "CL-901", "sha": sha, "by": "other"}]}
    kw = dict(KW, clears=clears)
    adm = PB.admit_self_resolved(KEY, {"CL-901": list(CELLS)}, [NOTE], touched=[KEPT_FILE], **kw)
    assert _kept(adm), adm.refusals


# ------------------------------------------------------------------------------------- the claim route --

def _tool(tmp_path, monkeypatch, open_rows=("CL-901",), files=()):
    from tools import fold_claim as TOOL
    from tools import fold_clusters as FC
    from adaptive_apex.governance import session_binding as SB
    from adaptive_apex.governance import sanction_ladder as LAD
    monkeypatch.setattr(SB, "route_refusal", lambda *a, **k: None)
    monkeypatch.setattr(LAD, "live_standing", lambda *a, **k: None)
    monkeypatch.setattr(TOOL, "_cluster", lambda key: SimpleNamespace(key=KEY, rows=("901",), alone=False,
                                                                      files=tuple(files)))
    monkeypatch.setattr(TOOL, "_behind_note", lambda *a, **k: None)
    monkeypatch.setattr(TOOL.SC, "rev", lambda *a, **k: "f" * 40)
    monkeypatch.setattr(FC, "ruling_blocked", lambda q, live=None: {})
    monkeypatch.setattr(TOOL, "_row_cells", lambda ids: {i: list(CELLS) for i in ids}, raising=False)
    monkeypatch.setattr(TOOL, "_open_of", lambda c: list(open_rows), raising=False)
    monkeypatch.setattr(PB, "readiness_of", lambda repo, rev="HEAD": (lambda n: (True, [])))
    p = tmp_path / NOTE
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("# R-CL901-1, self-resolved\n\nCL-901: step 1 ...\n", encoding="utf-8")
    led = tmp_path / "claims.jsonl"
    led.write_text("", encoding="utf-8")
    return TOOL, str(led)


def test_plant_the_claim_keeps_a_provisional_build_that_claims_kept_code(tmp_path, monkeypatch, capsys):
    TOOL, led = _tool(tmp_path, monkeypatch)
    rc = TOOL.main(["claim", KEY, "--session", "s", "--file", KEPT_FILE, "--provisional", NOTE],
                   repo=str(tmp_path), ledger=led, queue_ids=set())
    out = capsys.readouterr().out
    assert rc == 1 and "three kinds Hussain kept" in out and KEPT_FILE in out, out
    assert FCL.load(led) == []


def test_plant_the_claim_keeps_a_build_whose_cluster_declares_kept_code(tmp_path, monkeypatch, capsys):
    TOOL, led = _tool(tmp_path, monkeypatch, files=(KEPT_FILE,))
    rc = TOOL.main(["claim", KEY, "--session", "s", "--file", PLAIN, "--provisional", NOTE],
                   repo=str(tmp_path), ledger=led, queue_ids=set())
    out = capsys.readouterr().out
    assert rc == 1 and KEPT_FILE in out, out


def test_twin_the_claim_admits_a_provisional_build_off_the_kept_paths(tmp_path, monkeypatch, capsys):
    TOOL, led = _tool(tmp_path, monkeypatch, files=(PLAIN,))
    rc = TOOL.main(["claim", KEY, "--session", "s", "--file", PLAIN, "--provisional", NOTE],
                   repo=str(tmp_path), ledger=led, queue_ids=set())
    out = capsys.readouterr().out
    assert rc == 0 and "CLAIMED s/" + KEY in out, out


def test_twin_an_ordinary_claim_of_kept_code_is_not_read_for_kinds(tmp_path, monkeypatch, capsys):
    """The kinds guard a PROVISIONAL build; an ordinary claim (no self-resolved reading) is as before."""
    TOOL, led = _tool(tmp_path, monkeypatch)
    rc = TOOL.main(["claim", KEY, "--session", "s", "--file", KEPT_FILE], repo=str(tmp_path), ledger=led,
                   queue_ids=set())
    assert rc == 0, capsys.readouterr().out


# ----------------------------------------------------------- the admission's rows: the rows still open (O1) --

def test_pin_the_admission_reads_the_open_rows_the_board_reads(monkeypatch):
    """`_open_of` is `fold_clusters.open_in`, whose `open_rows` subtracts a fold-noted row whose Status is not OPEN
    (CL-1626, pinned in its own tests): a built row is not read by the kept-kind admission."""
    from tools import fold_claim as TOOL
    from tools import fold_clusters as FC
    monkeypatch.setattr(FC, "open_rows", lambda *a, **k: {"902"})
    c = FC.Cluster(key=KEY, mechanism="m", rows=("901", "902"), founded_on=("901",), files=(), tier=1)
    assert TOOL._open_of(c) == ["CL-902"]
