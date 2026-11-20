"""F46 REGISTER-SHAPE-UNWATCHED (CL-146, CL-161) — the registers' shape,
watched on its own account, and a re-render repaired without losing a row.

`adaptive_apex/governance/register_shape.py` is the module; the break test is
`scripts/mc_f46_register_shape.py`. These pin each claim the module makes on
planted tables small enough to read, plus the live registers and the real
2026-10-08 damage where they exist (skipped by ABSENCE only).
"""
from __future__ import annotations

import gzip
import inspect
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.governance import register_shape as RS            # noqa: E402
from adaptive_apex.governance.id_registry import (                    # noqa: E402
    DEFAULT_VAULT, RegisterShapeChanged, _cells, build_index, vault_present)

HDR = "| ID | Fault | Status |"
RULE = "|---|---|---|"
ROWS = ["| **CL-1** | plain words | OPEN |",
        "| **CL-2** | the span |ρ₁| here | OPEN |",          # a BARE pipe
        "| **CL-3** | escaped \\|δ̂\\| span | OPEN |"]       # an escaped one
DOC = "# register\n\nprose\n\n" + "\n".join([HDR, RULE] + ROWS) + "\n\nafter\n"


def obsidian(text: str, table_no: int = 0) -> str:
    """Obsidian 1.14.4 `getTableString` on ONE table (the gate's port)."""
    sys.path.insert(0, str(REPO / "scripts"))
    from mc_f46_register_shape import obsidian as _o
    return _o(text, table_no)


def vscode(text: str) -> str:
    from mc_f46_register_shape import vscode as _v
    return _v(text)


# ------------------------------------------------------------------ detect --

def test_the_house_style_reads_sound():
    r = RS.diagnose(DOC, "x.md")
    assert r.verdict == RS.SOUND and not r.rerendered


def test_an_obsidian_rerender_is_seen_and_the_completion_counted():
    bad = obsidian(DOC)
    f = RS.diagnose(bad, "x.md").rerendered
    assert len(f) == 1
    # CL-2's bare pipe made a 5-cell row, so every row was completed to 5
    assert f[0].completed_cells == 2 and f[0].header == ("ID", "Fault", "Status")


def test_the_writer_alters_content_around_a_bare_pipe_and_not_an_escaped_one():
    """CL-161's damage half, on a row small enough to read: the writer pads
    INSIDE `|ρ₁|` and leaves `\\|δ̂\\|` alone."""
    bad = obsidian(DOC)
    assert "|ρ₁|" not in bad and "| ρ₁" in bad
    assert "\\|δ̂\\|" in bad


def test_the_vscode_writer_is_seen_on_a_ragged_table():
    """Break-test finding: the first draft required EVERY line one width and
    was blind here — VS Code keeps the over-wide row's own cell count."""
    bad = vscode(DOC)
    lines = RS.tables(bad)[0].lines
    assert len({len(l) for l in lines}) > 1          # ragged
    big = "\n".join([HDR, RULE] + ROWS + [f"| **CL-{k}** | row {k} | OPEN |" for k in range(4, 14)])
    assert RS.diagnose(vscode(big), "x.md").verdict == RS.RERENDERED


def test_a_rerender_that_still_parses_is_still_reported():
    """A table already as wide as its header parses after a re-render; no
    reader would have said a word. The diagnosis does."""
    uniform = "\n".join([HDR, RULE, ROWS[0], "| **CL-4** | more | OPEN |",
                         "| **CL-5** | and more words | OPEN |"])
    r = RS.diagnose(obsidian(uniform), "x.md")
    assert r.verdict == RS.RERENDERED and "still parse" in r.cause


def _edited_over(text: str) -> str:
    """Re-render, then a session edits two rows back to the house style."""
    lines = obsidian(text).split("\n")
    t = RS.tables("\n".join(lines))[0]
    for k in (t.first + 2, t.first + 3):
        c = _cells(lines[k])
        c = c[:len(c) - RS._trailing_empty(c)]
        c[1] += " (edited after the re-render)"
        lines[k] = "| " + " | ".join(x.replace("|", "\\|") for x in c) + " |"
    return "\n".join(lines)


BIG = "\n".join([HDR, RULE, ROWS[0], ROWS[2]] + [f"| **CL-{k}** | row {k} | OPEN |" for k in range(4, 10)])


def test_a_rerender_edited_over_is_still_seen_as_a_residue():
    """Found by the gate's history leg: three re-renders were COMMITTED and
    then edited over, so their widths stopped agreeing. The padding stays."""
    res = _edited_over(BIG)
    f = RS.diagnose(res, "x.md").rerendered
    assert len(f) == 1 and f[0].residue_only and "RESIDUE" in RS.diagnose(res, "x.md").cause


def test_a_residue_is_restored_and_its_house_style_rows_are_kept_verbatim():
    res = _edited_over(BIG)
    r = RS.restore(res, [("HEAD", BIG)])
    assert RS.diagnose(r.text, "x.md").verdict == RS.SOUND
    assert r.counts().get(RS.KEPT) == 2
    content = lambda t: [RS._key(l) for l in t.split("\n") if not re.fullmatch(r"[\s|:-]+", l)]
    assert content(r.text) == content(res)          # a delimiter row's dashes are not content


def test_a_padded_baseline_row_is_never_a_source():
    """A baseline committed with the residue would put the damage back."""
    padded_head = obsidian(BIG)
    r = RS.restore(obsidian(BIG), [("HEAD (itself damaged)", padded_head)])
    assert RS.diagnose(r.text, "x.md").verdict == RS.SOUND
    assert all(p.source != "HEAD (itself damaged)" for p in r.proofs if p.row_id != "(rule row)")


def test_a_delimiter_row_wider_than_its_header_is_malformed():
    """The residue the 2026-10-08 repair left: GFM §4.10 ex. 203 does not
    recognise the table; `_is_rule_row` accepts it."""
    res = DOC.replace(RULE, "| --- | --- | --- | --- | ---- |")
    r = RS.diagnose(res, "x.md")
    assert r.verdict == RS.MALFORMED and "203" in r.cause


# ----------------------------------------------------------------- restore --

def test_restore_returns_every_row_to_its_baseline_bytes():
    bad = obsidian(DOC)
    r = RS.restore(bad, [("HEAD", DOC)])
    assert r.text == DOC and not r.refused
    assert r.counts().get(RS.RESTORED) == 5           # header, rule, three rows


def test_restore_rebuilds_a_new_row_and_refuses_an_overwide_one_it_cannot_place():
    pre = DOC.replace(ROWS[2], ROWS[2] + "\n| **CL-9** | written after the commit | OPEN |")
    r = RS.restore(obsidian(pre), [("HEAD", DOC)])
    assert r.text == pre and r.counts().get(RS.REBUILT) == 1
    # an EDITED bare-pipe row: nothing holds it, so it is refused, not guessed
    edited = DOC.replace("here |", "here, edited |")
    r2 = RS.restore(obsidian(edited), [("HEAD", DOC)])
    assert [p.row_id for p in r2.refused] == ["**CL-2**"]
    # and a snapshot that holds it makes it exact
    r3 = RS.restore(obsidian(edited), [("snapshot", edited), ("HEAD", DOC)])
    assert r3.text == edited and not r3.refused


def test_restore_never_touches_a_line_outside_a_rerendered_table():
    two = DOC + "\n| A | B |\n|---|---|\n| x | y |\n"
    bad = obsidian(two, 0)
    r = RS.restore(bad, [("HEAD", two)])
    assert r.text.split("\n")[-4:] == two.split("\n")[-4:]
    assert r.text == two


def test_restore_repairs_a_malformed_delimiter_row_and_skips_a_baseline_holding_it():
    res = DOC.replace(RULE, "| --- | --- | --- | --- | ---- |")
    r = RS.restore(res, [("stale snapshot", res), ("HEAD", DOC)])
    assert r.text == DOC and r.proofs[0].kind == RS.RESTORED and r.proofs[0].source == "HEAD"


def test_a_healthy_file_is_returned_unchanged():
    r = RS.restore(DOC, [("HEAD", DOC)])
    assert r.text == DOC and r.tables_restored == 0 and r.proofs == ()


# ------------------------------------------------------- readers say why --

@pytest.fixture
def vault_copy(tmp_path):
    if not vault_present():                                  # pragma: no cover
        pytest.skip("the vault is not mounted in this environment")
    (tmp_path / "05-build").mkdir()
    for reg in RS.site_registers():
        shutil.copy(DEFAULT_VAULT / "05-build" / reg, tmp_path / "05-build" / reg)
    return tmp_path


def _fault_table_no(text: str) -> int:
    return next(i for i, t in enumerate(RS.tables(text)) if _cells(t.lines[0])[:2] == ["ID", "Fault"])


def _with_bare_pipe_row(text: str) -> str:
    """The fault log as it was before R-F46-2: one row carrying a bare pipe,
    which is what makes a re-render complete every row and break the header."""
    t = RS.tables(text)[_fault_table_no(text)]
    lines = text.split("\n")
    lines.insert(t.last + 1, "| **CL-999** | planted | `x.py` | today |ρ₁| > 0.2 | measured "
                             "| why | eng | no | — | OPEN |")
    return "\n".join(lines)


def test_after_the_escape_a_rerender_of_the_fault_log_still_parses_and_is_still_seen(vault_copy):
    """What R-F46-2 bought, measured: with no bare pipe left in the fault log,
    a re-render completes no row, so every reader keeps working — and the
    shape watch is then the ONLY thing that sees it."""
    p = vault_copy / "05-build" / "open-items.md"
    text = p.read_text(encoding="utf-8")
    p.write_text(obsidian(text, _fault_table_no(text)), encoding="utf-8", newline="")
    build_index(vault_copy)                              # does not raise
    assert RS.diagnose(p.read_text(encoding="utf-8")).verdict == RS.RERENDERED


def test_a_reader_names_the_cause_and_the_safe_route(vault_copy):
    p = vault_copy / "05-build" / "open-items.md"
    text = _with_bare_pipe_row(p.read_text(encoding="utf-8"))
    p.write_text(obsidian(text, _fault_table_no(text)), encoding="utf-8", newline="")
    with pytest.raises(RegisterShapeChanged) as e:
        build_index(vault_copy)
    msg = str(e.value)
    assert "no table headed" in msg                      # the reader's own words stand
    assert "RE-RENDERED" in msg and "git checkout" in msg and "register_shape.py" in msg


def test_a_reshape_with_no_fingerprint_is_not_explained_away(vault_copy):
    """R4 clause (b): a renamed header is not a re-render and gets no story."""
    p = vault_copy / "05-build" / "open-items.md"
    p.write_text(p.read_text(encoding="utf-8").replace("| ID | Fault |", "| Id | Fault |"),
                 encoding="utf-8", newline="")
    with pytest.raises(RegisterShapeChanged) as e:
        build_index(vault_copy)
    assert "DIAGNOSIS" not in str(e.value)
    assert RS.diagnose(p.read_text(encoding="utf-8")).verdict == RS.UNPARSEABLE


# ------------------------------------------------------------------- alarm --

def test_the_alarm_fires_once_per_damaged_content_and_never_on_sound(vault_copy):
    from adaptive_apex.alerts import rules
    assert rules.register_shape(".", vault=vault_copy)[0] == []
    p = vault_copy / "05-build" / "open-items.md"
    text = p.read_text(encoding="utf-8")
    p.write_text(obsidian(text, _fault_table_no(text)), encoding="utf-8", newline="")
    c1, _ = rules.register_shape(".", vault=vault_copy)
    c2, _ = rules.register_shape(".", vault=vault_copy)
    assert len(c1) == 1 and c1[0].tier == rules.P1 and c1[0].title == "REGISTER RERENDERED"
    assert c1[0].key == c2[0].key                         # one condition, one key


def test_the_alarm_is_wired_into_evaluate():
    from adaptive_apex.alerts import rules
    # F46 / CL-788 (2026-11-20, A4): the call now also passes the liveness evaluate holds
    # (`register_shape(root, daemon_alive=daemon_alive)`); the pin is the wiring, not the argument list.
    # That the liveness reaches it is pinned in tests/test_cl788_fault_rows_and_loss_page.py.
    assert "register_shape(root" in inspect.getsource(rules.evaluate)


# ---------------------------------------------------------------- snapshot --

def test_a_snapshot_is_taken_only_of_a_sound_register_and_once_per_content(vault_copy, tmp_path):
    root = tmp_path / "root"
    got = RS.snapshot(str(root), stamp="2026-10-09T00:00:00", vault=vault_copy,
                      registers=["open-items.md"])
    assert got == {"open-items.md": "snapshot"}
    assert RS.snapshot(str(root), stamp="2026-10-09T00:01:00", vault=vault_copy,
                       registers=["open-items.md"]) == {"open-items.md": "unchanged"}
    p = vault_copy / "05-build" / "open-items.md"
    text = p.read_text(encoding="utf-8")
    p.write_text(obsidian(text, _fault_table_no(text)), encoding="utf-8", newline="")
    assert RS.snapshot(str(root), stamp="2026-10-09T00:02:00", vault=vault_copy,
                       registers=["open-items.md"]) == {"open-items.md": RS.RERENDERED}
    snaps = RS.snapshots(str(root), "open-items.md")
    assert len(snaps) == 1 and snaps[0][1] == text


def test_snapshots_are_pruned_to_the_newest_and_served_newest_first(vault_copy, tmp_path):
    root = tmp_path / "root"
    p = vault_copy / "05-build" / "open-items.md"
    base = p.read_text(encoding="utf-8")
    for k in range(5):
        p.write_text(base + f"\nedit {k}\n", encoding="utf-8", newline="")
        RS.snapshot(str(root), stamp=f"t{k}", vault=vault_copy, registers=["open-items.md"], keep=3)
    snaps = RS.snapshots(str(root), "open-items.md")
    assert [name.split()[1] for name, _ in snaps] == ["t4", "t3", "t2"]
    d = root / RS.DEFAULT_STORE / "open-items"
    assert len(list(d.glob("*.md.gz"))) == 3


# ---------------------------------------------------------------- the tool --

def test_the_repair_tool_dry_runs_writes_and_keeps_the_damage(vault_copy, monkeypatch, tmp_path):
    sys.path.insert(0, str(REPO / "tools"))
    import register_shape as tool
    monkeypatch.setattr(tool, "REPO", tmp_path)
    p = vault_copy / "05-build" / "open-items.md"
    good = p.read_text(encoding="utf-8")
    monkeypatch.setattr(tool, "_head", lambda v, r: good)
    p.write_text(obsidian(good, _fault_table_no(good)), encoding="utf-8", newline="")
    bad = p.read_bytes()
    assert tool.repair(vault_copy, "open-items.md", write=False) == 0 and p.read_bytes() == bad
    assert tool.repair(vault_copy, "open-items.md", write=True) == 0
    assert p.read_text(encoding="utf-8") == good
    kept = list((tmp_path / RS.DEFAULT_STORE / "open-items").glob("damaged-*.md.gz"))
    assert len(kept) == 1 and gzip.open(kept[0]).read() == bad


def test_the_repair_tool_refuses_to_write_what_it_cannot_prove(tmp_path, monkeypatch):
    sys.path.insert(0, str(REPO / "tools"))
    import register_shape as tool
    monkeypatch.setattr(tool, "REPO", tmp_path)
    v = tmp_path / "v"
    (v / "05-build").mkdir(parents=True)
    edited = DOC.replace("here |", "here, edited |")
    p = v / "05-build" / "open-items.md"
    p.write_text(obsidian(edited), encoding="utf-8", newline="")
    monkeypatch.setattr(tool, "_head", lambda vv, r: DOC)
    before = p.read_bytes()
    assert tool.repair(v, "open-items.md", write=True) == 2
    assert p.read_bytes() == before


# --------------------------------------------------------------- the estate --

def test_the_live_registers_read_sound():
    if not vault_present():                                  # pragma: no cover
        pytest.skip("the vault is not mounted in this environment")
    reps, diags = RS.watch()
    assert diags == []
    assert {r.register: r.verdict for r in reps} == {r: RS.SOUND for r in RS.site_registers()}


def test_the_module_reads_no_clock_and_draws_no_randomness():
    src = inspect.getsource(RS)
    for banned in ("time.time(", "datetime.now", "date.today", "import random", "random."):
        assert banned not in src, banned


FORENSIC = Path(os.environ.get("LOCALAPPDATA", "")) / "Temp" / "claude" / \
    "C--dev-AdaptiveApex-Adaptive-Apex-OneClick-Prod" / \
    "7fa63f23-e72d-44d3-8086-05de7870677a" / "scratchpad" / "open-items.MANGLED-BACKUP.md"


def test_the_real_damage_is_reproduced_by_the_port_and_undone_by_restore():
    """The 14:11 file, kept by session -10. The pre-image is vault commit
    0037794; the one row the port does not reproduce is CL-140, its owner's
    uncommitted edit — the only content difference the record names."""
    if not FORENSIC.is_file():                               # pragma: no cover
        pytest.skip("the 2026-10-08 forensic copy is not on this machine")
    pre = subprocess.run(["git", "-C", str(DEFAULT_VAULT), "show",
                          "0037794:05-build/open-items.md"], capture_output=True,
                         text=True, encoding="utf-8").stdout
    if not pre:                                              # pragma: no cover
        pytest.skip("vault commit 0037794 is not reachable")
    dmg = FORENSIC.read_text(encoding="utf-8")
    rep = obsidian(pre, _fault_table_no(pre)).split("\n")
    D = dmg.split("\n")
    differ = [D[i][:13] for i in range(len(D)) if D[i] != rep[i]]
    assert differ == ["| **CL-140** "], differ
    r = RS.restore(dmg, [("HEAD", pre)])
    assert RS.diagnose(r.text).verdict == RS.SOUND and not r.refused
    out, base = r.text.split("\n"), set(pre.split("\n"))
    for cid in ("CL-15", "CL-76", "CL-77"):
        line = next(l for l in out if l.startswith(f"| **{cid}** |"))
        assert line in base, cid                             # byte-exact
