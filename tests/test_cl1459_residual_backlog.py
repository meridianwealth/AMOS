"""F345 / CL-1459: the settled-residual BACKLOG, the rows settled before CL-1223's guard.

The fault (`research/R-CL1459-settled-residual-backlog.md`, Gap): `register_schema.settling_breaches` reads
TRANSITIONS only ("It reads transitions only, so no inherited row can refuse"), so the 1,216 fault-log rows that
read settled with no `Residual:` declaration (measured 2026-12-22 on the live vault) are never asked again, and
nothing records which of them were read. The build: a census of those rows (`register_schema.undeclared_settled`,
the guard's own readers) and one writer that APPENDS a dated declaration to a settled cell, in the guard's grammar,
naming its basis, through the door's lock, onto the working copy and a HEAD-plus-mine blob
(`tools/residual_backlog.py`).

Plants are RED on the pre-build tree (nothing counts the backlog; nothing writes a declaration). Twins are the
same registers with the backlog read, or rows the census must leave out.
"""
from __future__ import annotations

import subprocess

import pytest

from adaptive_apex.governance import git_env as GE
from adaptive_apex.governance import register_schema as RS
from adaptive_apex.governance.id_registry import FAULT_LOG_SITE, ISSUANCE_SITES

LIVE = ISSUANCE_SITES[0].header
FLOG = FAULT_LOG_SITE.header
FIX = "FIXED 2026-11-20 (session A9, addendum 1)"
ON, BY = "2026-12-22", "A13"
BASIS = "read in code: `scripts/loop_first_pass.py` calls reserve_dated (commit 7fc20e56)"


def _live_row(rid: str) -> str:
    cells = {h: "-" for h in LIVE}
    cells.update({"Seq": "1", "Order": "1", "id": rid, "Item": "A short item", "Status": "OPEN",
                  "Verified by": "`tests/x.py`", "Source": "addendum 1"})
    return "| " + " | ".join(cells[h] for h in LIVE) + " |"


def _fault_row(rid: str, status: str) -> str:
    cells = {h: "-" for h in FLOG}
    cells.update({"ID": f"**{rid}**", "Fault": f"fault {rid}", "Status": status})   # the live register's form
    return "| " + " | ".join(cells[h].replace("|", "\\|") for h in FLOG) + " |"


def _table(header, rows) -> str:
    return "\n".join(["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|", *rows])


def _register(**status: str) -> str:
    rows = {"CL-1": "OPEN", "CL-2": "OPEN", "CL-3": FIX,
            "CL-4": FIX + ". Residual: none", "CL-5": FIX + ". ~~Residual: none~~",
            "CL-6": "**DONE** 2026-11-02 (addendum 2). Residual: CL-2"}
    rows.update({k.replace("_", "-"): v for k, v in status.items()})
    faults = [_fault_row(k, v) for k, v in rows.items()]
    return ("# Open items\n\n" + _table(LIVE, [_live_row("CR-ALPHA")]) + "\n\n## Fault log\n\n"
            + _table(FLOG, faults) + "\n")


def _status(text: str, rid: str) -> str:
    return RS._fault_rows(text)[rid].cell("Status")


def _tool():
    from tools import residual_backlog as RB
    return RB


# ------------------------------------------------------------------ the census
def test_plant_the_census_names_every_settled_row_without_a_declaration():
    """CL-3 (no declaration) and CL-5 (the declaration only in struck text) are the backlog; CL-4 and CL-6
    declare; CL-1 and CL-2 read OPEN and are not the census's."""
    assert RS.undeclared_settled(_register()) == ["CL-3", "CL-5"]


def test_plant_the_census_orders_by_number_not_by_text():
    t = _register(CL_10=FIX, CL_9=FIX)
    assert RS.undeclared_settled(t) == ["CL-3", "CL-5", "CL-9", "CL-10"]


def test_twin_a_register_whose_backlog_is_read_has_an_empty_census():
    t = _register(CL_3=FIX + ". Residual: none", CL_5=FIX + ". Residual: CL-1")
    assert RS.undeclared_settled(t) == []


def test_twin_an_open_row_is_never_in_the_census():
    t = _register(CL_3="OPEN — ~~FIXED~~ reopened 2026-12-01")
    assert "CL-3" not in RS.undeclared_settled(t)


# ------------------------------------------------------------------ the declaration
def test_plant_declare_appends_a_dated_none_the_guards_reader_reads():
    RB = _tool()
    old = _register()
    new = RB.declare_text(old, [RB.Decl("CL-3", (), BASIS)], on=ON, by=BY)
    cell = _status(new, "CL-3")
    assert cell.startswith(FIX), "the settled cell is APPENDED to, never rewritten (S6)"
    assert RS.residual_declaration(cell) == ()
    assert ON in cell and BY in cell and BASIS in cell, "the note is dated, signed and names its basis (R1)"
    assert RS.undeclared_settled(new) == ["CL-5"]
    assert RS.regressions(old, new) == [], "the route's own checks read the write as clean"


def test_plant_declare_names_an_open_carrier():
    RB = _tool()
    new = RB.declare_text(_register(), [RB.Decl("CL-3", ("CL-1", "CL-2"), BASIS)], on=ON, by=BY)
    assert RS.residual_declaration(_status(new, "CL-3")) == ("CL-1", "CL-2")


def test_plant_declare_changes_only_the_named_line():
    RB = _tool()
    old = _register()
    new = RB.declare_text(old, [RB.Decl("CL-3", (), BASIS), RB.Decl("CL-5", ("CL-2",), BASIS)],
                          on=ON, by=BY)
    a, b = old.split("\n"), new.split("\n")
    assert len(a) == len(b)
    changed = [x for x, y in zip(a, b) if x != y]
    assert [c.split(" | ")[0] for c in changed] == ["| **CL-3**", "| **CL-5**"]
    for x, y in zip(a, b):
        if x != y:
            assert y.startswith(x[:-2].rstrip()), "an append, never an edit of the existing bytes"


@pytest.mark.parametrize("decl, why", [
    (("CL-1", (), BASIS), "reads OPEN"),                      # an OPEN row is not the backlog
    (("CL-4", (), BASIS), "already declares"),                # declared rows are read already
    (("CL-6", ("CL-1",), BASIS), "already declares"),
    (("CL-3", ("CL-4",), BASIS), "does not read OPEN"),       # a settled carrier carries nothing
    (("CL-3", ("CL-999",), BASIS), "does not read OPEN"),     # no such row
    (("CL-3", ("CL-3",), BASIS), "itself"),                   # a row cannot carry its own residual
    (("CL-77", (), BASIS), "exactly one"),                    # no such row
    (("CL-3", (), ""), "basis"),                              # R1: never blank
    (("CL-3", (), "it is fine"), "basis"),                    # a basis names its evidence
    (("CL-3", (), BASIS + " | x"), "pipe"),                   # would break the row
    (("CL-3", (), BASIS + "\nx"), "newline"),
    (("CL-3", (), BASIS + " ~~x~~"), "strike"),
    (("CL-3", (), BASIS + " Residual: none"), "Residual:"),   # one declaration per note
])
def test_plant_a_declaration_the_guard_would_not_read_is_refused(decl, why):
    RB = _tool()
    old = _register()
    with pytest.raises(RB.DeclareRefused, match=why):
        RB.declare_text(old, [RB.Decl(*decl)], on=ON, by=BY)


def test_plant_a_stray_residual_word_outside_the_grammar_is_refused_not_buried():
    """A settled cell that already carries `Residual:` outside the grammar (CL-1247 on the live vault) would
    still read undeclared after an append, because the guard's reader refuses the whole cell: the writer
    names it rather than writing a declaration the census cannot see."""
    RB = _tool()
    old = _register(CL_3=FIX + ". Residual: the throughput gap")
    with pytest.raises(RB.DeclareRefused, match="outside the grammar"):
        RB.declare_text(old, [RB.Decl("CL-3", (), BASIS)], on=ON, by=BY)


def test_plant_the_same_row_twice_in_one_batch_is_refused():
    RB = _tool()
    with pytest.raises(RB.DeclareRefused, match="twice"):
        RB.declare_text(_register(), [RB.Decl("CL-3", (), BASIS), RB.Decl("CL-3", ("CL-1",), BASIS)],
                        on=ON, by=BY)


def test_plant_a_bad_date_is_refused():
    RB = _tool()
    with pytest.raises(RB.DeclareRefused, match="date"):
        RB.declare_text(_register(), [RB.Decl("CL-3", (), BASIS)], on="22/12/2026", by=BY)


def test_twin_the_declared_row_still_reads_settled_to_every_first_word_reader():
    from adaptive_apex.governance.red_routing import row_reads_open
    RB = _tool()
    new = RB.declare_text(_register(), [RB.Decl("CL-3", (), BASIS)], on=ON, by=BY)
    assert not row_reads_open(RS._fault_rows(new)["CL-3"])


def test_parse_residual_spellings():
    RB = _tool()
    assert RB.parse_residual("none") == ()
    assert RB.parse_residual("CL-1, CL-2") == ("CL-1", "CL-2")
    assert RB.parse_residual("cl-7") == ("CL-7",)
    with pytest.raises(RB.DeclareRefused):
        RB.parse_residual("see CL-2")


def test_read_batch_tsv(tmp_path):
    RB = _tool()
    p = tmp_path / "b.tsv"
    p.write_bytes(("# row\tresidual\tbasis\nCL-3\tnone\t" + BASIS + "\nCL-5\tCL-2\t" + BASIS + "\n")
                  .encode("utf-8"))
    assert RB.read_batch(p) == [RB.Decl("CL-3", (), BASIS), RB.Decl("CL-5", ("CL-2",), BASIS)]


# ------------------------------------------------------------------ the write, on a throwaway vault
def _git(repo, *a):
    return subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True, text=True,
                          env=GE.scratch_env(repo)).stdout


@pytest.fixture()
def vault(tmp_path):
    repo = tmp_path / "vault"
    (repo / "05-build").mkdir(parents=True)
    _git(tmp_path, "init", "-q", str(repo))
    _git(repo, "config", "user.email", "t@t")
    _git(repo, "config", "user.name", "t")
    (repo / RS.REGISTER_PATH).write_bytes(_register().encode("utf-8"))
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "base")
    return repo


def test_plant_apply_writes_the_working_copy_and_a_head_plus_mine_blob(vault, tmp_path):
    """A peer's uncommitted row edit stays in the working copy and is NOT carried into the blob that lands."""
    RB = _tool()
    wc = vault / RS.REGISTER_PATH
    peer = _register().replace("| **CL-2** | fault CL-2", "| **CL-2** | fault CL-2 (peer edit)")
    wc.write_bytes(peer.encode("utf-8"))
    blob = tmp_path / "blob.md"
    out = RB.apply(vault, [RB.Decl("CL-3", (), BASIS)], on=ON, by=BY, write=True, blob_out=blob,
                   lock=tmp_path / "door.lock")
    w = wc.read_bytes().decode("utf-8")
    b = blob.read_bytes().decode("utf-8")
    assert "(peer edit)" in w and "(peer edit)" not in b
    assert RS.residual_declaration(_status(w, "CL-3")) == ()
    assert RS.residual_declaration(_status(b, "CL-3")) == ()
    head = _git(vault, "show", "HEAD:" + RS.REGISTER_PATH)
    assert b.replace(_status(b, "CL-3"), FIX) == head, "the blob is HEAD plus the one note"
    assert out["rows"] == ["CL-3"] and out["head"]
    assert b"\r" not in blob.read_bytes() and b"\r" not in wc.read_bytes()


def test_twin_a_dry_run_writes_nothing(vault, tmp_path):
    RB = _tool()
    wc = vault / RS.REGISTER_PATH
    before = wc.read_bytes()
    blob = tmp_path / "blob.md"
    RB.apply(vault, [RB.Decl("CL-3", (), BASIS)], on=ON, by=BY, write=False, blob_out=blob,
             lock=tmp_path / "door.lock")
    assert wc.read_bytes() == before and not blob.exists()


def test_plant_a_carrier_open_only_in_the_working_copy_is_refused(vault, tmp_path):
    """What lands is the blob: a carrier the working copy opened and HEAD does not carry is no carrier."""
    RB = _tool()
    wc = vault / RS.REGISTER_PATH
    wc.write_bytes(_register(CL_7="OPEN").encode("utf-8"))
    with pytest.raises(RB.DeclareRefused, match="does not read OPEN"):
        RB.apply(vault, [RB.Decl("CL-3", ("CL-7",), BASIS)], on=ON, by=BY, write=True,
                 blob_out=tmp_path / "blob.md", lock=tmp_path / "door.lock")
    assert "Residual" not in _status(wc.read_bytes().decode("utf-8"), "CL-3")


def test_cli_census_prints_the_count(vault, capsys):
    RB = _tool()
    assert RB.main(["census", "--vault", str(vault), "--ids"]) == 0
    out = capsys.readouterr().out
    assert "undeclared 2" in out and "CL-3" in out and "CL-5" in out
