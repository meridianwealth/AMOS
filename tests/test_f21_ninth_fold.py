"""F21 ninth fold (2026-11-12, session A5): CL-360, CL-453, CL-533.
research/R-F21-governance-tooling-ninth.md carries the route, the measurement
and the pre-registered invariants. Every plant below was run on the pre-fix
code and seen to fail before the fix (drill step 12)."""
import os
import subprocess
import threading
import time
from pathlib import Path

import pytest

from adaptive_apex.governance import commit_guard as CG
from adaptive_apex.governance import done_index as DI
from adaptive_apex.governance import git_env
from adaptive_apex.governance import landed_imports as LI
from adaptive_apex.governance import locked_append as LA

STAMP = "A U Thor <a@example.invalid> 1700000000 +0000"
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"

#: Found offline by pure hashing (research §12): two commits over the empty
#: tree with these messages share a 7-hex prefix, and the blob shares the
#: 7-hex prefix of the commit `cl360 plant target`.
COMMIT_PAIR = ("cl360 plant commit 10721", "cl360 plant commit 11463")
PAIR_PREFIX = "21a6f40"
BLOB_BODY = "cl360 blob 287769890\n"
TARGET_MSG = "cl360 plant target"
TARGET_PREFIX = "22afc45"


def git(repo, *args, input=None, env_extra=None):
    env = git_env.scratch_env(repo, GIT_AUTHOR_NAME="A U Thor", GIT_AUTHOR_EMAIL="a@example.invalid",
                              GIT_COMMITTER_NAME="A U Thor", GIT_COMMITTER_EMAIL="a@example.invalid",
                              GIT_AUTHOR_DATE="1700000000 +0000", GIT_COMMITTER_DATE="1700000000 +0000",
                              **(env_extra or {}))
    # bytes on stdin: a text-mode pipe writes os.linesep on Windows, which
    # would change every planted blob's id
    r = subprocess.run(["git", "-C", str(repo), *args],
                       input=None if input is None else input.encode("utf-8"),
                       capture_output=True, env=env)
    assert r.returncode == 0, (args, r.stderr)
    return r.stdout.decode("utf-8", "replace").strip()


def fresh_repo(tmp_path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q")
    return repo


def plumbing_commit(repo, msg):
    return git(repo, "commit-tree", EMPTY_TREE, "-m", msg)


# ----------------------------------------------------------------- CL-360

def test_cl360_a_prefix_shared_with_a_blob_still_resolves_to_its_commit(tmp_path):
    """PLANT: a 7-hex citation that a BLOB also matches. Pre-fix,
    `_commit_touches` ran `git show <prefix>` with no type hint, which git
    refuses as ambiguous, so the named commit silently named nothing."""
    repo = fresh_repo(tmp_path)
    target = plumbing_commit(repo, TARGET_MSG)
    blob = git(repo, "hash-object", "-w", "--stdin", input=BLOB_BODY)
    assert target[:7] == blob[:7] == TARGET_PREFIX
    shown = subprocess.run(["git", "-C", str(repo), "show", "--name-only", "--format=", TARGET_PREFIX],
                           capture_output=True, text=True, env=git_env.scratch_env(repo))
    assert shown.returncode != 0          # the pre-fix path's failure, live
    state, full, _ = DI.resolve_ref(TARGET_PREFIX, repo=repo)
    assert (state, full) == (DI.REF_RESOLVED, target)


def test_cl360_twin_an_unshared_prefix_resolves_as_before(tmp_path):
    repo = fresh_repo(tmp_path)
    c = plumbing_commit(repo, "cl360 twin")
    assert DI.resolve_ref(c[:7], repo=repo)[:2] == (DI.REF_RESOLVED, c)


def test_cl360_two_commits_sharing_the_prefix_read_ambiguous_naming_both(tmp_path):
    repo = fresh_repo(tmp_path)
    a, b = (plumbing_commit(repo, m) for m in COMMIT_PAIR)
    assert a[:7] == b[:7] == PAIR_PREFIX
    state, full, cands = DI.resolve_ref(PAIR_PREFIX, repo=repo)
    assert state == DI.REF_AMBIGUOUS and full is None and set(cands) == {a, b}
    assert DI.resolve_ref(a[:8] if a[:8] != b[:8] else a, repo=repo)[:2] == (DI.REF_RESOLVED, a)


def test_cl360_a_hash_this_repository_never_held_reads_absent(tmp_path):
    """A vault commit cited in the register: ABSENT, skipped as before."""
    repo = fresh_repo(tmp_path)
    plumbing_commit(repo, "cl360 something")
    assert DI.resolve_ref("6f0f063", repo=repo)[0] == DI.REF_ABSENT


def test_cl360_an_ambiguous_citation_is_named_in_the_verdict(monkeypatch):
    """The row's verdict says the citation is ambiguous rather than reading
    as if it named nothing."""
    from adaptive_apex.governance.id_registry import ISSUANCE_SITES, Issuance, IssuanceState
    header = ISSUANCE_SITES[0].header
    slots = {h.lower().replace(" ", "_"): i for i, h in enumerate(header)}

    def _cells(**named):
        out = [""] * len(header)
        for k, v in named.items():
            out[slots[k]] = v          # an unknown column raises KeyError
        return tuple(out)
    LIVE_SITE = ISSUANCE_SITES[0].key
    real = DI.resolve_ref
    monkeypatch.setattr(DI, "resolve_ref",
                        lambda ref, repo=None: (DI.REF_AMBIGUOUS, None, ("a" * 40, "b" * 40))
                        if ref == "abcdef1" else real(ref, repo=repo))
    planted = Issuance(
        qualified="REG-998", prefix="REG", local="998", register="open-items.md", line=1,
        state=IssuanceState.ACTIVE, text="x", qualified_at_source=True, site_key=LIVE_SITE,
        cells=_cells(seq="Z98", id="REG-998", item="x", owner="engineering",
                     status="**BUILT 2099-01-01** `abcdef1`", blocked_on="none", tier="1",
                     workstream="multiplier", milestone="all", pinned_by="pinned",
                     verified_by="`adaptive_apex/governance/authority.py`", source="998"))
    v = DI.verify_item(planted, "")
    assert v.state == DI.CLAIMED_NOT_VERIFIED
    assert "abcdef1" in v.why and "ambiguous" in v.why.lower()


# ----------------------------------------------------------------- CL-453

def _ledger_world(tmp_path, n=2000):
    repo = fresh_repo(tmp_path)
    base = "".join(f"line {i}\n" for i in range(n))
    committed = base + "## Addendum 1 committed by me\n"
    full = repo / "MILESTONE_LEDGER.md"
    full.write_bytes((base + "## Addendum 2 a peer's uncommitted\n").encode())
    return repo, full, base, committed


def _sync_with_append_in_window(monkeypatch, repo, full, base, committed):
    """Append, through the appenders' own lock, at the moment the sync opens
    its temp — inside the compare-to-rename window."""
    real = CG.tempfile.mkstemp
    th = []

    def hooked(*a, **k):
        t = threading.Thread(target=LA.append_line, args=(str(full), "## Addendum 3 appended in the window"),
                             kwargs={"timeout": 30})
        t.start()
        th.append(t)
        t.join(timeout=0.5)
        return real(*a, **k)
    monkeypatch.setattr(CG.tempfile, "mkstemp", hooked)
    r = CG.sync_worktree(str(repo), "MILESTONE_LEDGER.md", base, committed)
    monkeypatch.setattr(CG.tempfile, "mkstemp", real)
    for t in th:
        t.join(timeout=30)
    return r, full.read_text(encoding="utf-8")


def test_cl453_an_append_in_the_merge_forward_window_survives(tmp_path, monkeypatch):
    """PLANT: pre-fix, the line appended under MILESTONE_LEDGER.md.lock while
    the sync wrote and renamed was LOST and the sync read MERGED_UNION."""
    repo, full, base, committed = _ledger_world(tmp_path)
    r, txt = _sync_with_append_in_window(monkeypatch, repo, full, base, committed)
    assert r.state == "MERGED_UNION"
    assert "Addendum 3 appended in the window" in txt
    assert "Addendum 1 committed by me" in txt and "Addendum 2 a peer's uncommitted" in txt


def test_cl453_twin_no_append_merges_exactly_as_before(tmp_path):
    repo, full, base, committed = _ledger_world(tmp_path)
    r = CG.sync_worktree(str(repo), "MILESTONE_LEDGER.md", base, committed)
    txt = full.read_text(encoding="utf-8")
    assert r.state == "MERGED_UNION"
    assert txt.endswith("## Addendum 2 a peer's uncommitted\n## Addendum 1 committed by me\n") or \
        txt.endswith("## Addendum 1 committed by me\n## Addendum 2 a peer's uncommitted\n")


def test_cl453_a_held_lock_leaves_the_file_as_it_was_and_says_locked(tmp_path):
    repo, full, base, committed = _ledger_world(tmp_path)
    before = full.read_bytes()
    with CG.sidecar_lock(str(full)):
        r = CG.sync_worktree(str(repo), "MILESTONE_LEDGER.md", base, committed, lock_timeout=0.2)
    assert r.state == "LOCKED" and full.read_bytes() == before


def test_cl453_a_file_no_appender_locks_takes_no_sidecar(tmp_path):
    """No `.lock` litter beside every synced file: only the ledger, or a file
    whose sidecar already exists, is locked."""
    repo = fresh_repo(tmp_path)
    f = repo / "notes.md"
    f.write_text("a\nmine\n", encoding="utf-8")
    r = CG.sync_worktree(str(repo), "notes.md", "a\n", "a\ntheirs\n")
    assert r.state in ("MERGED", "MERGED_UNION")
    assert not (repo / "notes.md.lock").exists()


# ----------------------------------------------------------------- CL-533

def _land_world(tmp_path, files: dict) -> tuple:
    repo = fresh_repo(tmp_path)
    for rel, text in files.items():
        p = repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8", newline="\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "head")
    return repo, git(repo, "rev-parse", "HEAD")


def _planned(repo, changes: dict) -> dict:
    out = {}
    for rel, text in changes.items():
        out[rel] = ("100644", None if text is None else git(repo, "hash-object", "-w", "--stdin", input=text))
    return out


HEAD_FILES = {
    "adaptive_apex/__init__.py": "",
    "adaptive_apex/defs.py": "class Cluster:\n    def __init__(self, name):\n        self.name = name\n",
    "adaptive_apex/use.py": "from adaptive_apex.defs import Cluster\nX = Cluster(name='a')\n",
    "tools/__init__.py": "",
    "tools/gen.py": "from adaptive_apex.defs import Cluster\nC = [Cluster(name='g')]\n\nif __name__ == '__main__':\n    print(C)\n",
    "scripts/run.py": "print('runs at import')\n",
}


def test_cl533_a_generated_keyword_the_landed_tree_cannot_take_is_refused(tmp_path):
    """PLANT, the 0cd79a38 shape: a generator's output carries a keyword the
    HEAD definition lacks. Pre-fix, nothing on the route imported anything."""
    repo, head = _land_world(tmp_path, HEAD_FILES)
    bad = HEAD_FILES["tools/gen.py"].replace("Cluster(name='g')", "Cluster(name='g', founded_on='x')")
    rd = LI.check(repo, head, _planned(repo, {"tools/gen.py": bad}))
    assert rd.state == LI.REFUSED
    assert [r for r, _ in rd.refused] == ["tools/gen.py"]
    assert "founded_on" in rd.refused[0][1]
    assert LI.reasons(rd) and "CL-533" in LI.reasons(rd)[0]


def test_cl533_twin_the_same_landing_carrying_both_halves_is_clean(tmp_path):
    repo, head = _land_world(tmp_path, HEAD_FILES)
    gen = HEAD_FILES["tools/gen.py"].replace("Cluster(name='g')", "Cluster(name='g', founded_on='x')")
    defs = "class Cluster:\n    def __init__(self, name, founded_on=None):\n        self.name = name\n"
    rd = LI.check(repo, head, _planned(repo, {"tools/gen.py": gen, "adaptive_apex/defs.py": defs}))
    assert rd.state == LI.CLEAN and not rd.refused and rd.checked >= 3


def test_cl533_a_definition_change_breaking_an_unlanded_importer_is_refused(tmp_path):
    repo, head = _land_world(tmp_path, HEAD_FILES)
    defs = "class Cluster:\n    def __init__(self, label):\n        self.label = label\n"
    rd = LI.check(repo, head, _planned(repo, {"adaptive_apex/defs.py": defs}))
    assert rd.state == LI.REFUSED
    assert {r for r, _ in rd.refused} == {"adaptive_apex/use.py", "tools/gen.py"}


def test_cl533_a_module_already_broken_at_head_is_inherited_not_refused(tmp_path):
    files = dict(HEAD_FILES, **{"adaptive_apex/use.py": "from adaptive_apex.defs import Nope\n"})
    repo, head = _land_world(tmp_path, files)
    defs = HEAD_FILES["adaptive_apex/defs.py"] + "\nVERSION = 2\n"
    rd = LI.check(repo, head, _planned(repo, {"adaptive_apex/defs.py": defs}))
    assert rd.state == LI.CLEAN
    assert [r for r, _ in rd.inherited] == ["adaptive_apex/use.py"]


def test_cl533_an_unguarded_script_is_compiled_never_run(tmp_path):
    repo, head = _land_world(tmp_path, HEAD_FILES)
    ok = LI.check(repo, head, _planned(repo, {"scripts/run.py": "print('still runs at import')\n"}))
    assert ok.state == LI.CLEAN
    bad = LI.check(repo, head, _planned(repo, {"scripts/run.py": "print('broken'\n"}))
    assert bad.state == LI.REFUSED and bad.refused[0][0] == "scripts/run.py"
    assert "SyntaxError" in bad.refused[0][1]


def test_cl533_a_landing_with_no_code_is_not_relevant(tmp_path):
    repo, head = _land_world(tmp_path, dict(HEAD_FILES, **{"README.md": "x\n"}))
    assert LI.check(repo, head, _planned(repo, {"README.md": "y\n"})).state == LI.NOT_RELEVANT


def test_cl533_a_check_past_its_budget_refuses_nothing(tmp_path):
    files = dict(HEAD_FILES)
    repo, head = _land_world(tmp_path, files)
    slow = "import time\ntime.sleep(5)\n"
    rd = LI.check(repo, head, _planned(repo, {"adaptive_apex/slow.py": slow}), budget_s=1.0)
    assert rd.state == LI.UNMEASURED and not rd.refused and not LI.reasons(rd)


def test_cl533_a_named_module_is_allowed_through(tmp_path):
    repo, head = _land_world(tmp_path, HEAD_FILES)
    bad = HEAD_FILES["tools/gen.py"].replace("Cluster(name='g')", "Cluster(nope=1)")
    rd = LI.check(repo, head, _planned(repo, {"tools/gen.py": bad}))
    assert LI.reasons(rd) and not LI.reasons(rd, allow=["tools/gen.py"])
