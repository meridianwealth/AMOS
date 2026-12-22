"""F46 / CL-1496: a fault-log row written MIS-SHAPED is refused at commit and named by the shape check.

The fault: on 2026-12-21 vault ae042223 (session A11, F67) landed CL-1131 and
CL-1133 with 11 cells against the fault log's 10-cell header (a bare pipe in
`level|cross_up` and `enter|strict`). `register_schema.violations` read row
shape only on the live register table, so the vault commit route named
nothing; `register_shape.diagnose` read the file SOUND; and every reader of
the two rows raised `RowShapeUnknown` until 3afb0aae.

Each plant replays that shape on a synthetic register; each twin is the same
row with its pipe escaped. The plants are RED on 62616e1b (the base this was
built on): `violations` had no fault-log read and `diagnose` had no MISSHAPED.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from adaptive_apex.governance import git_env as GE
from adaptive_apex.governance import register_schema as SC
from adaptive_apex.governance import register_shape as RS
from adaptive_apex.governance import safe_commit as SAFE
from adaptive_apex.governance.id_registry import (
    FAULT_LOG_HEADER, ISSUANCE_SITES, MISSHAPED_ROWS)

LIVE = ISSUANCE_SITES[0].header
LEGACY = ISSUANCE_SITES[1].header
SUPERSEDED = ISSUANCE_SITES[2].header


def _table(header, *rows) -> str:
    return "\n".join(("| " + " | ".join(header) + " |",
                      "|" + "|".join("---" for _ in header) + "|") + rows)


def _live_row(rid: str) -> str:
    cells = {h: "-" for h in LIVE}
    cells.update({"Seq": "1", "Order": "DONE", "id": rid, "Item": "An item",
                  "Status": "OPEN", "Source": "addendum 1"})
    return "| " + " | ".join(cells[h] for h in LIVE) + " |"


def _fault_row(rid: str, fault: str = "A fault", status: str = "OPEN") -> str:
    cells = {h: "-" for h in FAULT_LOG_HEADER}
    cells.update({"ID": f"**{rid}**", "Fault": fault, "Where": "`x.py`",
                  "Owner": "eng", "Needs a ruling": "no", "Status": status})
    return "| " + " | ".join(cells[h] for h in FAULT_LOG_HEADER) + " |"


#: CL-1131's own words at ae042223, the pipe left bare (the plant) or escaped (the twin).
BARE = "a `level|cross_up` rule read as a crossing"
ESCAPED = "a `level\\|cross_up` rule read as a crossing"


def _register(*fault_rows: str, legacy: bool = True) -> str:
    parts = ["# Open items", "", _table(LIVE, _live_row("CR-ALPHA")), ""]
    if legacy:
        parts += ["## Legacy", "", _table(LEGACY, "| 1 | old | eng | - | CLOSED |"), ""]
    parts += ["## Superseded", "", _table(SUPERSEDED, "| CR-OLD |" + " - |" * 10), ""]
    parts += ["## Fault log", "", _table(FAULT_LOG_HEADER, *fault_rows), ""]
    return "\n".join(parts)


HEAD = _register(_fault_row("CL-1"))


# ------------------------------------------------------- the commit route --

def test_plant_a_bare_pipe_in_a_new_fault_row_is_refused():
    """RED on the base: `violations` read no fault-log row, so ae042223 landed."""
    rs = SC.regressions(HEAD, _register(_fault_row("CL-1"), _fault_row("CL-2", BARE)))
    assert len(rs) == 1 and "row CL-2 " in rs[0] and "row-shape" in rs[0]
    assert "\\|" in rs[0] and "RowShapeUnknown" in rs[0]          # it names the cure


def test_twin_the_same_row_with_its_pipe_escaped_passes():
    assert SC.regressions(HEAD, _register(_fault_row("CL-1"), _fault_row("CL-2", ESCAPED))) == []


def test_plant_an_existing_fault_row_edited_into_a_bare_pipe_is_refused():
    rs = SC.regressions(HEAD, _register(_fault_row("CL-1", BARE)))
    assert len(rs) == 1 and "row CL-1 " in rs[0]


def test_a_fault_row_mis_shaped_at_head_is_inherited_not_refused():
    """The census rule: a commit is refused only for what it makes worse."""
    head = _register(_fault_row("CL-1", BARE))
    assert SC.regressions(head, _register(_fault_row("CL-1", BARE + ", edited"),
                                          _fault_row("CL-2"))) == []


def test_a_named_row_is_allowed():
    new = _register(_fault_row("CL-1"), _fault_row("CL-2", BARE))
    assert SC.regressions(HEAD, new, allow=["CL-2"]) == []


def test_plant_a_legacy_table_row_mis_shaped_is_refused():
    """Every table site of the register is read for shape, not only the fault log."""
    new = HEAD.replace("| 1 | old | eng | - | CLOSED |", "| 1 | old | a | b | eng | - | CLOSED |")
    rs = SC.regressions(HEAD, new)
    assert len(rs) == 1 and "row-shape" in rs[0]


def test_plant_a_table_site_dropped_by_the_commit_is_refused_and_one_already_absent_is_not():
    """Reading a site for shape never passes it by finding nothing."""
    rs = SC.regressions(HEAD, _register(_fault_row("CL-1"), legacy=False))
    assert len(rs) == 1 and "site-absent" in rs[0]
    head = _register(_fault_row("CL-1"), legacy=False)
    assert SC.regressions(head, _register(_fault_row("CL-1"), _fault_row("CL-2"), legacy=False)) == []


def _git(repo, *a):
    return subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True,
                          text=True, env=GE.scratch_env(repo)).stdout


def test_the_route_itself_refuses_it_on_a_throwaway_vault(tmp_path):
    """`safe_commit.plan`, the vault route's own call, carries the refusal."""
    repo = tmp_path / "vault"
    (repo / "05-build").mkdir(parents=True)
    _git(tmp_path, "init", "-q", str(repo))
    _git(repo, "config", "user.email", "t@t")
    _git(repo, "config", "user.name", "t")
    (repo / SC.REGISTER_PATH).write_text(HEAD, encoding="utf-8", newline="")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "base")
    (repo / SC.REGISTER_PATH).write_text(
        _register(_fault_row("CL-1"), _fault_row("CL-2", BARE)), encoding="utf-8", newline="")
    p = SAFE.plan(str(repo), [SC.REGISTER_PATH], estate=False)
    assert [r for r in p.reasons if "row-shape" in r and "CL-2" in r]


# ------------------------------------------------------- the shape report --

def test_plant_a_mis_shaped_fault_row_reads_misshaped_not_sound():
    """RED on the base: `diagnose` read ae042223's register SOUND."""
    rep = RS.diagnose(_register(_fault_row("CL-1"), _fault_row("CL-2", BARE)))
    assert rep.verdict == RS.MISSHAPED
    assert len(rep.misshaped) == 1 and "(CL-2): 11 cells, header 10" in rep.misshaped[0]
    assert "\\|" in rep.route and "--repair` cannot" in rep.route


def test_twin_the_escaped_row_reads_sound():
    rep = RS.diagnose(_register(_fault_row("CL-1"), _fault_row("CL-2", ESCAPED)))
    assert rep.verdict == RS.SOUND and rep.misshaped == ()


def test_a_declared_mis_shaped_row_is_a_known_reading_not_new_damage():
    """`id_registry.MISSHAPED_ROWS` stays declared by CL-161's ruling (addendum 669)."""
    rid = MISSHAPED_ROWS[0]
    retired = ("# Retired\n\n" + _table(ISSUANCE_SITES[3].header,
               f"| {rid} | a | b | c | d | e | f | g | h | i | j |") + "\n")
    assert RS.diagnose(retired, "retired-items.md").verdict == RS.SOUND
    undeclared = retired.replace(f"| {rid} |", "| 77 |")
    assert RS.diagnose(undeclared, "retired-items.md").verdict == RS.MISSHAPED


def test_a_re_render_still_outranks_a_mis_shape_and_carries_the_rows():
    text = _register(_fault_row("CL-1"), _fault_row("CL-2", BARE))
    lines = text.split("\n")
    w = max(len(l) for l in lines if l.startswith("|"))
    aligned = "\n".join((l[:-1].ljust(w - 1) + "|") if l.startswith("|") and l.endswith("|")
                        and not set(l) <= set("|-") else l for l in lines)
    rep = RS.diagnose(aligned)
    assert rep.verdict in (RS.RERENDERED, RS.MISSHAPED)
    assert any("(CL-2)" in m for m in rep.misshaped)


def _vault_with(tmp_path: Path, text: str) -> Path:
    (tmp_path / "05-build").mkdir()
    (tmp_path / "05-build" / "open-items.md").write_text(text, encoding="utf-8", newline="")
    return tmp_path


def test_the_alarm_pages_a_mis_shape_at_p2_once_per_content(tmp_path):
    from adaptive_apex.alerts import rules
    v = _vault_with(tmp_path, _register(_fault_row("CL-1"), _fault_row("CL-2", BARE)))
    c1, _ = rules.register_shape(".", vault=v)
    c2, _ = rules.register_shape(".", vault=v)
    assert len(c1) == 1 and c1[0].tier == rules.P2 and c1[0].title == "REGISTER MISSHAPED"
    assert c1[0].key == c2[0].key and "(CL-2)" in " ".join(c1[0].lines)


def test_twin_the_alarm_is_silent_on_the_escaped_row(tmp_path):
    from adaptive_apex.alerts import rules
    v = _vault_with(tmp_path, _register(_fault_row("CL-1"), _fault_row("CL-2", ESCAPED)))
    assert rules.register_shape(".", vault=v)[0] == []


def test_the_repair_door_names_the_rows_and_writes_nothing(tmp_path, capsys):
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "register_shape_tool", Path(__file__).resolve().parents[1] / "tools" / "register_shape.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    text = _register(_fault_row("CL-1"), _fault_row("CL-2", BARE))
    v = _vault_with(tmp_path, text)
    assert tool.repair(v, "open-items.md", write=True) == 2
    out = capsys.readouterr().out
    assert "MIS-SHAPED" in out and "(CL-2)" in out and "NOT WRITTEN" in out
    assert (v / "05-build" / "open-items.md").read_text(encoding="utf-8") == text


@pytest.mark.parametrize("rid", ["CL-1131", "CL-1133"])
def test_replay_ae042223_is_refused_and_named(rid):
    """The real fault, replayed on the vault's own history where it is mounted."""
    from adaptive_apex.governance.vault_path import vault_root
    v = vault_root()
    if v is None or not (Path(v) / ".git").exists():
        pytest.skip("the vault is not mounted in this environment")

    def show(c):
        r = subprocess.run(["git", "-C", str(v), "show", f"{c}:{SC.REGISTER_PATH}"],
                           capture_output=True, env=GE.scrubbed())
        if r.returncode:
            pytest.skip(f"vault commit {c} is not in this clone")
        return r.stdout.decode("utf-8")
    new = show("ae042223")
    assert any(f"row {rid} " in r and "row-shape" in r for r in SC.regressions(show("ae042223^"), new))
    assert any(f"({rid})" in m for m in RS.diagnose(new).misshaped)
