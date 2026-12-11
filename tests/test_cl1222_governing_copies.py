"""F238 / CL-1222: the governing text read in both copies of the vault. Plants first: a
working-copy edit of an architecture line nobody committed (the S03 shape), and a
ratified amendment file never committed (the 03-decisions shape). Twins: a whitespace and
line-ending difference only, and a file outside the governing directories."""

import subprocess
from pathlib import Path

from adaptive_apex.governance import git_env
from adaptive_apex.governance import governing_copies as GC
from adaptive_apex.alerts import rules, wording

S03 = ("Out of scope at baseline: unrestricted autonomy, external client capital, "
       "self-amendment, autonomous Sharia interpretation.\n")


def _git(repo, *args):
    subprocess.run(["git", *args], cwd=str(repo), check=True, capture_output=True,
                   env=git_env.scratch_env(repo, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
                                           GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t"))


def _vault(tmp_path) -> Path:
    v = tmp_path / "vault"
    for rel, text in (("01-architecture/S03-purpose-and-scope.md", "# S03\n\n" + S03),
                      ("01-architecture/S21.md", "| a | b |\n|---|---|\n| 1 | 2 |\n"),
                      ("03-decisions/ARCH06-Amendment-S35.md", "Status: RATIFIED\n"),
                      ("05-build/open-items.md", "| row |\n")):
        p = v / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode("utf-8"))
    _git(v, "init", "-q")
    _git(v, "config", "core.autocrlf", "false")
    _git(v, "add", "-A")
    _git(v, "commit", "-q", "-m", "snapshot")
    return v


def test_plant_an_uncommitted_architecture_edit_and_an_untracked_amendment_are_named(tmp_path):
    v = _vault(tmp_path)
    p = v / "01-architecture/S03-purpose-and-scope.md"
    p.write_text(p.read_text(encoding="utf-8").replace(
        "self-amendment,", "self-amendment without accountability,"), encoding="utf-8")
    (v / "03-decisions/ARCH06-Amendment-S10-placement-map-anchor.md").write_text(
        "Status: RATIFIED by Hussain, 2026-09-11\nbody\n", encoding="utf-8")
    gc = GC.compare(v)
    assert gc.unread == "" and gc.head
    got = {(d.kind, d.path, d.added, d.removed) for d in gc.items}
    assert got == {
        (GC.MODIFIED, "01-architecture/S03-purpose-and-scope.md", 1, 1),
        (GC.UNTRACKED, "03-decisions/ARCH06-Amendment-S10-placement-map-anchor.md", 2, 0)}
    cands, diags = rules.governing_copies(str(tmp_path), vault=v)
    assert diags == [] and len(cands) == 1
    c = cands[0]
    assert c.tier == rules.P2 and c.key.startswith("governing_copies:")
    assert "S03-purpose-and-scope.md" in c.lines[0] and "UNTRACKED" in c.lines[0]
    assert wording.plain(c)[0].startswith("The architecture or decision records")


def test_twin_whitespace_line_endings_and_non_governing_files_are_not_disagreement(tmp_path):
    v = _vault(tmp_path)
    t = v / "01-architecture/S21.md"
    t.write_bytes(b"|  a  |  b  |\r\n|---|---|\r\n|  1  |  2  |\r\n")   # re-padded cells, CRLF
    (v / "05-build/open-items.md").write_text("| row |\n| new row |\n", encoding="utf-8")
    (v / "05-build/new-view.md").write_text("x\n", encoding="utf-8")
    gc = GC.compare(v)
    assert gc.items == () and gc.unread == ""
    assert rules.governing_copies(str(tmp_path), vault=v) == ([], [])


def test_one_state_is_one_key_and_a_new_state_is_a_new_key(tmp_path):
    v = _vault(tmp_path)
    (v / "03-decisions/A.md").write_text("x\n", encoding="utf-8")
    k1 = rules.governing_copies(str(tmp_path), vault=v)[0][0].key
    assert rules.governing_copies(str(tmp_path), vault=v)[0][0].key == k1
    (v / "03-decisions/B.md").write_text("y\n", encoding="utf-8")
    assert rules.governing_copies(str(tmp_path), vault=v)[0][0].key != k1


def test_a_vault_git_cannot_read_is_named_never_agreement(tmp_path):
    plain = tmp_path / "not-a-repo"
    (plain / "01-architecture").mkdir(parents=True)
    gc = GC.compare(plain)
    assert gc.items == () and gc.unread
    cands, diags = rules.governing_copies(str(tmp_path), vault=plain)
    assert cands == [] and diags and "unread" in diags[0]


def _disagreeing_vault(tmp_path) -> Path:
    v = _vault(tmp_path)
    (v / "03-decisions/ARCH06-Amendment-S10-placement-map-anchor.md").write_text(
        "Status: RATIFIED\n", encoding="utf-8")
    return v


def test_plant_the_alerts_loop_record_is_written_then_read_by_the_rule(tmp_path):
    """The loop's path: observe writes the record under the estate root, the rule reads it
    (no vault argument), and a re-observation within the period writes nothing."""
    v = _disagreeing_vault(tmp_path)
    root = tmp_path / "estate"
    root.mkdir()
    rec = GC.observe(str(root), now=1000.0, vault=v)
    assert rec and rec["items"] and (root / GC.STORE_REL).is_file()
    cands, diags = rules.governing_copies(str(root))
    assert diags == [] and len(cands) == 1 and "UNTRACKED" in cands[0].lines[0]
    assert GC.observe(str(root), now=1000.0 + GC.OBSERVE_EVERY_S - 1, vault=v) is None
    again = GC.observe(str(root), now=1000.0 + GC.OBSERVE_EVERY_S, vault=v)
    assert again["at"] == 1000.0 and again["checked_at"] == 1000.0 + GC.OBSERVE_EVERY_S
    assert rules.governing_copies(str(root))[0][0].key == cands[0].key


def test_twin_an_estate_with_no_record_is_never_read_against_the_vault(tmp_path, monkeypatch):
    """The regression the first draft caused (test_alerts' green estate paged on the live
    vault): an estate root that carries no record is never compared against any vault, by
    the rule or by evaluate; only the absence is named."""
    def refuse(*a, **k):
        raise AssertionError("the rule compared a vault for an estate with no record")
    monkeypatch.setattr(GC, "compare", refuse)
    root = tmp_path / "estate"
    root.mkdir()
    cands, diags = rules.governing_copies(str(root))
    assert cands == [] and diags and "none yet" in diags[0]
    cands, diags = rules.evaluate(str(root), now=1000.0, day="2026-12-11")
    assert not any(c.key.startswith("governing_copies:") for c in cands)
    assert any("governing copies record: none yet" in d for d in diags)
