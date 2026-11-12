"""F164 / CL-679: the rule-mapping guard (`adaptive_apex/governance/
claude_md_mapping.py`) catches a dropped rule, and the restructure's two
mechanical proofs hold on the real CLAUDE.md: the split rejoins byte for byte
(`tools/claude_md_split.py`) and the drafted core carries every rule.

Before the restructure lands, the "real file" tests build the core draft from
the CURRENT CLAUDE.md in a temporary folder; nothing here reads or writes the
live CLAUDE.md beyond reading it."""
from __future__ import annotations

import pathlib
import subprocess
import sys

import pytest

from adaptive_apex.governance import claude_md_mapping as m

REPO = pathlib.Path(__file__).resolve().parents[1]
OLD = (REPO / "CLAUDE.md").read_text(encoding="utf-8")
MEASURE = REPO / "artifacts" / "f164_pointer_use_2026-11-12" / "measure.json"


def _draft(tmp_path) -> str:
    out = tmp_path / "core.md"
    subprocess.run([sys.executable, str(REPO / "research" / "F164-drafts" / "build_core.py"),
                    str(REPO / "CLAUDE.md"), str(MEASURE), str(out)],
                   check=True, capture_output=True, text=True)
    return out.read_text(encoding="utf-8")


def test_the_drafted_core_carries_every_rule(tmp_path):
    """TWIN: the draft built from the current CLAUDE.md maps completely."""
    assert m.unmapped(OLD, _draft(tmp_path)) == []


def test_a_dropped_negation_is_caught(tmp_path):
    """PLANT: S1 loses its 'Never' — the most expensive kind of drift."""
    draft = _draft(tmp_path)
    planted = draft.replace("- **S1** Never regress a passing test.",
                            "- **S1** Regress a passing test rarely.")
    assert planted != draft
    missing = m.unmapped(OLD, planted)
    assert any(r.startswith("Never regress") for r, _ in missing)


def test_one_word_changed_in_a_verbatim_rule_is_caught(tmp_path):
    """PLANT: R4's load-bearing clause (c) paraphrased by one word."""
    draft = _draft(tmp_path)
    planted = draft.replace("NEVER THE VALUE of one", "rarely the value of one", 1)
    assert planted != draft
    missing = m.unmapped(OLD, planted)
    assert ("R4 — ROUTE BEFORE DECLARING BROKEN.", "<the whole rule, verbatim>") in missing


def test_a_standing_rule_of_the_dated_region_is_required_whole(tmp_path):
    """PLANT: the CL-167 git rule removed from the core."""
    draft = _draft(tmp_path)
    start = draft.index("**Standing rule, extended (CL-167")
    end = draft.index("\n\n", start)
    planted = draft[:start] + draft[end:]
    names = [r for r, _ in m.unmapped(OLD, planted)]
    assert any(n.startswith("Standing rule, extended (CL-167") for n in names)


def test_every_named_rule_note_still_exists_in_the_old_text():
    """The hand-listed rule notes cannot silently lose a member: each must be
    findable in the text the guard reads."""
    for head in m.RULE_NOTES:
        assert head in OLD.replace("\r\n", "\n"), head


def test_a_rule_note_missing_from_the_old_text_is_reported_not_skipped():
    old = OLD.replace("*Dated addition, 2026-09-10 (append; addendum 250):*", "*gone*")
    missing = m.unmapped(old, old)
    assert ("*Dated addition, 2026-09-10 (append; addendum 250):*",
            "<the note itself is absent from the old text>") in missing


def test_the_old_text_maps_to_itself():
    assert m.unmapped(OLD, OLD) == []


def test_the_split_rejoins_byte_for_byte(tmp_path):
    d, p = tmp_path / "detail.md", tmp_path / "pointers.md"
    tool = str(REPO / "tools" / "claude_md_split.py")
    subprocess.run([sys.executable, tool, "split", "--src", str(REPO / "CLAUDE.md"),
                    "--detail", str(d), "--pointers", str(p)], check=True, capture_output=True)
    r = subprocess.run([sys.executable, tool, "check", "--src", str(REPO / "CLAUDE.md"),
                        "--detail", str(d), "--pointers", str(p)], capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.startswith("PROVEN")
    # PLANT: one character of the pointer file lost.
    p.write_text(p.read_text(encoding="utf-8")[:-1], encoding="utf-8", newline="")
    r = subprocess.run([sys.executable, tool, "check", "--src", str(REPO / "CLAUDE.md"),
                        "--detail", str(d), "--pointers", str(p)], capture_output=True, text=True)
    assert r.returncode == 1 and r.stdout.startswith("NOT PROVEN")


def test_a_sentence_anchor_is_read_from_the_old_note_and_required(tmp_path):
    """PLANT: the governing-sections sentence of the Sharia clarification is
    cut from the draft. The guard holds no copy of it (a section number in
    code reads to the vault walk as code citing that section); it reads the
    sentence from the old note and still requires it."""
    draft = _draft(tmp_path)
    i = draft.index("Compliance is governed by")
    planted = draft[:i] + draft[i + len("Compliance is governed by"):]
    missing = [a for _, a in m.unmapped(OLD, planted)]
    assert any(a.startswith("Compliance is governed by") for a in missing)
