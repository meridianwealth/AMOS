"""F164 / CL-679 steps 1 and 3 (RULED by Hussain, ledger notes 0d3eed58 and
680102f8): the CLAUDE.md cut-over and the per-prompt pointer hook.

The cut-over is rehearsed on a COPY of the old text in a temporary folder:
nothing here writes the live CLAUDE.md. Before the cut-over lands the copy is
CLAUDE.md; after it, it is CLAUDE_DETAIL.md and POINTERS.md rejoined."""
from __future__ import annotations

import io
import json
import pathlib
import subprocess
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO / "tools" / "hooks"))
import claude_md_split as cs  # noqa: E402
import prompt_pointers as pp  # noqa: E402

MEASURE = REPO / "artifacts" / "f164_pointer_use_2026-11-12" / "measure.json"


def _old() -> str:
    if (REPO / "CLAUDE_DETAIL.md").exists():
        return cs.rejoin((REPO / "CLAUDE_DETAIL.md").read_text(encoding="utf-8"),
                         (REPO / "POINTERS.md").read_text(encoding="utf-8"))
    return (REPO / "CLAUDE.md").read_text(encoding="utf-8")


def _root(tmp_path) -> pathlib.Path:
    root = tmp_path / "root"
    root.mkdir()
    (root / "CLAUDE.md").write_text(_old(), encoding="utf-8", newline="")
    return root


def _cut(root) -> int:
    return cs.main(["cutover", "--root", str(root), "--measure", str(MEASURE),
                    "--date", "2026-11-12", "--source-commit", "test"])


def test_the_cutover_writes_three_files_whose_split_rejoins_to_the_old_text(tmp_path):
    """TWIN: the healthy cut-over. The detail and pointer files rejoin to the
    old text byte for byte, and the new core carries every rule."""
    root = _root(tmp_path)
    old = (root / "CLAUDE.md").read_text(encoding="utf-8")
    assert _cut(root) == 0
    detail = (root / "CLAUDE_DETAIL.md").read_text(encoding="utf-8")
    pointers = (root / "POINTERS.md").read_text(encoding="utf-8")
    core = (root / "CLAUDE.md").read_text(encoding="utf-8")
    assert cs.rejoin(detail, pointers) == old
    assert cs.cutover_check(old, core, detail, pointers) == []
    assert len(core) * 4 < len(old), "the core must be a fraction of the old file"
    assert "this file was SPLIT, not rewritten" in core and "{{" not in core


def test_the_cutover_is_one_time(tmp_path):
    """PLANT: a second run would split the CORE; it is refused, nothing written."""
    root = _root(tmp_path)
    assert _cut(root) == 0
    core = (root / "CLAUDE.md").read_text(encoding="utf-8")
    with pytest.raises(cs.SplitRefused):
        _cut(root)
    assert (root / "CLAUDE.md").read_text(encoding="utf-8") == core


def test_a_failed_proof_writes_nothing(tmp_path, monkeypatch, capsys):
    """PLANT: any failing proof (here forced) refuses the cut-over and leaves
    the old CLAUDE.md as it was, with no detail or pointer file."""
    root = _root(tmp_path)
    old = (root / "CLAUDE.md").read_text(encoding="utf-8")
    monkeypatch.setattr(cs, "cutover_check", lambda *a: ["unmapped: [planted] rule"])
    assert _cut(root) == 1
    assert "CUTOVER REFUSED" in capsys.readouterr().out
    assert (root / "CLAUDE.md").read_text(encoding="utf-8") == old
    assert not (root / "CLAUDE_DETAIL.md").exists() and not (root / "POINTERS.md").exists()


def test_the_start_hook_reads_every_old_rule_from_the_core(tmp_path):
    """Condition (d): the start hook's standing-rule lines still resolve."""
    import session_start as hook
    root = _root(tmp_path)
    old = (root / "CLAUDE.md").read_text(encoding="utf-8")
    assert _cut(root) == 0
    rules = hook.standing_rules((root / "CLAUDE.md").read_text(encoding="utf-8"))
    assert len(rules) >= len(hook.standing_rules(old))
    assert not [r for r in rules if r.rstrip().endswith(":") and not r.startswith("R1")]


def test_the_prompt_hook_serves_the_governing_row_with_its_corrections(tmp_path):
    root = _root(tmp_path)
    assert _cut(root) == 0
    text = (root / "POINTERS.md").read_text(encoding="utf-8")
    out = pp.text_for("I found a fault, how do I log it?", text)
    assert "tools/log_fault.py" in out and len(out) <= pp.CAP + 200
    out = pp.text_for("who do I send a self-resolved provisional ruling to", text)
    assert "amos-assistant" in out, "the 'pointer above' correction must ride with its row"


def test_the_prompt_hook_says_nothing_on_a_short_prompt():
    assert pp.text_for("yes", "| Question | Where the answer lives |\n|---|---|\n| **yes?** | `a/b.py` |\n") == ""


def test_the_prompt_hook_never_fails_a_prompt(tmp_path, monkeypatch, capsys):
    """PLANT: bad input, a missing pointer file and a crashing lookup all exit
    0 and print nothing: a broken helper must cost the session nothing."""
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(tmp_path))
    for stdin in ("not json", json.dumps({"prompt": "how do I log a fault please"})):
        monkeypatch.setattr(sys, "stdin", io.StringIO(stdin))
        assert pp.main() == 0
    (tmp_path / "POINTERS.md").write_text("x", encoding="utf-8")
    monkeypatch.setattr(pp, "text_for", lambda *a: 1 / 0)
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps({"prompt": "how do I log a fault please"})))
    assert pp.main() == 0
    assert capsys.readouterr().out == ""


def test_the_prompt_hook_runs_as_a_process(tmp_path):
    """The hook as Claude Code runs it: a process reading the event on stdin."""
    root = _root(tmp_path)
    assert _cut(root) == 0
    r = subprocess.run([sys.executable, str(REPO / "tools" / "hooks" / "prompt_pointers.py")],
                       input=json.dumps({"prompt": "where does the kill switch decide a missing file"}),
                       capture_output=True, text=True, encoding="utf-8",
                       env={**__import__("os").environ, "CLAUDE_PROJECT_DIR": str(root)})
    assert r.returncode == 0 and "kill_switch.py" in r.stdout


HANDOFF = ("HAND-OFF, steps 1 and 3 LANDED, ledger addendum 1181. Claim released. LANDED: the core is "
           "now structured, the hook is wired in settings, the skill is in place, all files confirmed in "
           "the live tree. FOR HUSSAIN - RULINGS: the remaining steps are unruled. STILL OPEN: the close "
           "cannot pass while the row is open, the start hook has no line naming the lookup. SUITE: full "
           "suite collected and passed, two failures predate this build, both notes conform. " * 2)


def test_a_long_peer_message_draws_no_pointer(tmp_path):
    """PLANT (measured live 2026-11-13: three peer messages each drew a row
    and an unrelated dated note): a hand-off report is not a lookup."""
    root = _root(tmp_path)
    assert _cut(root) == 0
    text = (root / "POINTERS.md").read_text(encoding="utf-8")
    assert pp.text_for(HANDOFF, text) == ""


def test_a_real_question_is_still_served_and_carries_no_standalone_note(tmp_path):
    """TWIN: a pointer question is served its row; no note is attached on its
    own words (a correction of the row itself still rides with it)."""
    root = _root(tmp_path)
    assert _cut(root) == 0
    text = (root / "POINTERS.md").read_text(encoding="utf-8")
    out = pp.text_for("how do I log a new defect I found", text)
    assert "tools/log_fault.py" in out and "matched on its own words" not in out
