"""F152 / CL-635 — the `build-method` skill POINTS at the method; it never holds it.

The method is ledger addendum 411 (verbatim) and the drill's order is
`FIX_DRILL.md` ("The one copy ... none restates it"). The skill loads both at
invocation through `tools/build_method.py`. These tests hold the three things
the build promised:

  * the skill's text, and the tool's, share no run of words with either record
    (an 8-word shingle is far below any sentence of the method, and far above
    a tool name or a two-word label);
  * the tool reads the records as they are, byte for byte;
  * the tool FAILS LOUDLY — exit 2 and a STOP line — when addendum 411 cannot
    be read, is missing, is not the method, or the drill's table is gone. A
    skill whose injected command exits non-zero aborts its invocation (Claude
    Code skills docs: "A failed command aborts the entire skill invocation").
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools import build_method as bm  # noqa: E402
from adaptive_apex.governance.ruling_record import addendum_block  # noqa: E402

SKILL = ROOT / ".claude" / "skills" / "build-method" / "SKILL.md"
TOOL = ROOT / "tools" / "build_method.py"
SHINGLE = 8


def _words(text: str):
    return re.findall(r"[a-z0-9]+", text.lower())


def _shingles(text: str, n: int = SHINGLE):
    w = _words(text)
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


def _records():
    """The records as the TOOL reads them (from a worktree, the main tree's)."""
    from adaptive_apex.governance.live_root import ledger_path, live_root

    ledger = ledger_path(ROOT).read_text(encoding="utf-8")
    drill = (live_root(ROOT) / "FIX_DRILL.md").read_text(encoding="utf-8")
    block = addendum_block(ledger, bm.METHOD_ADDENDUM)
    assert block, "addendum 411 must be in this commit's ledger"
    return block, drill


def _fake_root(tmp_path: Path, ledger: str, drill: str) -> Path:
    (tmp_path / "MILESTONE_LEDGER.md").write_text(ledger, encoding="utf-8")
    (tmp_path / "FIX_DRILL.md").write_text(drill, encoding="utf-8")
    return tmp_path


# ------------------------------------------------------------ no copy anywhere
def test_the_skill_holds_no_copy_of_the_method_or_the_drill():
    block, drill = _records()
    text = SKILL.read_text(encoding="utf-8")
    shared = _shingles(text) & (_shingles(block) | _shingles(drill))
    assert not shared, f"the skill restates the record: {sorted(shared)[:5]}"


def test_the_tool_holds_no_copy_of_the_method_or_the_drill():
    block, drill = _records()
    shared = _shingles(TOOL.read_text(encoding="utf-8")) & (_shingles(block) | _shingles(drill))
    assert not shared, f"the tool restates the record: {sorted(shared)[:5]}"


def test_the_copy_check_would_see_a_pasted_sentence():
    """The twin: a skill that pastes one line of the method is caught."""
    block, drill = _records()
    line = next(l for l in block.splitlines() if l.startswith("> ") and len(_words(l)) >= SHINGLE)
    assert _shingles("intro\n" + line) & _shingles(block)


# ------------------------------------------------------------ the skill points
def test_the_skill_loads_the_tool_at_invocation():
    text = SKILL.read_text(encoding="utf-8")
    assert text.startswith("---\n"), "frontmatter first"
    front = text.split("---", 2)[1]
    assert re.search(r"^name:\s*build-method\s*$", front, re.M)
    assert re.search(r"^description:\s*\S", front, re.M)
    # the docs: the placeholder runs only where `!` starts a line or follows whitespace
    assert re.search(r"(^|\s)!`py -3\.14 tools/build_method\.py`", text, re.M), \
        "the skill must inject the tool's output, not carry text of its own"


# ------------------------------------------------------------ reads verbatim
def test_the_tool_prints_addendum_411_and_the_table_verbatim():
    block, drill = _records()
    out = bm.render(ROOT)
    assert block.rstrip() in out
    assert bm.drill_table(drill).rstrip() in out
    for i, l in enumerate(drill.splitlines(), 1):
        if bm._DATED.match(l):
            assert f"FIX_DRILL.md:{i} " in out


# ------------------------------------------------------------ fails loudly
def _run(root: Path):
    return subprocess.run([sys.executable, str(TOOL), "--check", "--root", str(root)],
                          capture_output=True, text=True, encoding="utf-8", cwd=str(ROOT))


def test_a_missing_ledger_stops(tmp_path):
    (tmp_path / "FIX_DRILL.md").write_text("x", encoding="utf-8")
    r = _run(tmp_path)
    assert r.returncode == 2 and bm.STOP in r.stdout


def test_a_ledger_without_addendum_411_stops(tmp_path):
    block, drill = _records()
    ledger = "# ledger\n\n## Addendum 410 — something else (2026-09-25)\n\nbody\n"
    r = _run(_fake_root(tmp_path, ledger, drill))
    assert r.returncode == 2 and "addendum 411 is not in the ledger" in r.stdout


def test_an_addendum_411_that_is_not_the_method_stops(tmp_path):
    _block, drill = _records()
    ledger = "## Addendum 411 — a renumbered stranger (2026-09-25)\n\nbody\n\n## Addendum 412 — next\n"
    r = _run(_fake_root(tmp_path, ledger, drill))
    assert r.returncode == 2 and "no longer names the build method" in r.stdout


def test_a_drill_without_its_table_stops(tmp_path):
    block, _drill = _records()
    r = _run(_fake_root(tmp_path, block, "# FIX DRILL\n\nno table here\n"))
    assert r.returncode == 2 and "step table" in r.stdout


def test_the_real_records_read_clean():
    """The healthy twin of the four stops above, through the same subprocess."""
    r = _run(ROOT)
    assert r.returncode == 0, r.stdout
    assert r.stdout == ""
