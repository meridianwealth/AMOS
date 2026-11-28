"""F119 / CL-737: a shared copy left BEHIND HEAD is repaired at the next landing.

`adaptive_apex/governance/commit_guard.py` `sync_worktree`, wired by
`tools/safe_commit.py` (in-tree blob landings) and
`adaptive_apex/governance/safe_commit.py` `after_worktree_landing` (worktree
landings). Research note `research/R-CL737-shared-ledger-copy-behind-head.md`,
sections 12-18; gate `scripts/mc_cl737.py` (GREEN at 4ecdf9ea, record
`artifacts/gate/mc_cl737_run2_4ecdf9ea.json`).

THE GAP (note section 14.1). Once the shared copy missed one landing, every
later sync merged against the landing's OWN parent, the wrong base: it
CONFLICTed on every landing, or, where the missed change was a strike, a
deletion or a mid-file note, it returned MERGED_UNION WITHOUT that change and
said nothing (section 15). An appender writing during the merge left it RACED.

  D1  `history`: the base is the commit closest to the copy (multiset distance),
      walked from the landing's parent, streamed, K = 120, stop after 20
  D2  `_added` aligns only the middle, the common head and tail trimmed
  D3  RACED is redone from the new bytes at most twice (redo-only; section 18)
  D4  a worktree landing whose shared sync is not clean records the committed
      lines the shared copy lacks, keyed to the SHARED tree (as in-tree does)

Each RED plant is the fault and reads RED on the code before this build; each
GREEN twin is the same path, healthy.
"""
from __future__ import annotations

import collections
import difflib
import os
import random
from pathlib import Path

import pytest

from adaptive_apex.governance import commit_guard as CG
from adaptive_apex.governance import git_env
from adaptive_apex.governance import safe_commit as SC

PATH = "MILESTONE_LEDGER.md"


def git(d, *a):
    return git_env.run_scratch(["git", *a], cwd=d, text=True, encoding="utf-8",
                               env=git_env.scrubbed(), check=True).stdout.strip()


def write(d, text, rel=PATH):
    Path(d, rel).write_text(text, encoding="utf-8", newline="\n")


def read(d, rel=PATH):
    return Path(d, rel).read_bytes().decode("utf-8").replace("\r\n", "\n")


def nb(text):
    return collections.Counter(ln for ln in text.split("\n") if ln.strip())


def holds(after, committed, extra=()):
    want = nb(committed)
    want.update(extra)
    have = nb(after)
    return all(have[ln] >= k for ln, k in want.items())


V0 = "".join(f"## Addendum {n}\nbody line {n} of the ledger, long enough\n\n" for n in range(1, 41))
Y = "body line 12 of the ledger, long enough"
PEER = "PEER UNCOMMITTED NOTE, not yet landed"


@pytest.fixture
def chain(tmp_path):
    """A repository whose history is `texts`, committed in order; returns (dir, shas)."""
    def make(texts):
        d = str(tmp_path / "r")
        os.makedirs(d)
        for a in (("init", "-q", "-b", "main"), ("config", "user.email", "t@t"),
                  ("config", "user.name", "t"), ("config", "core.autocrlf", "false"),
                  ("config", "commit.gpgsign", "false")):
            git(d, *a)
        shas = []
        for i, t in enumerate(texts):
            write(d, t)
            git(d, "add", PATH)
            git(d, "commit", "-q", "-m", f"v{i}")
            shas.append(git(d, "rev-parse", "HEAD"))
        return d, shas
    return make


# ------------------------------------------------------------------ D1 --

def test_red_a_copy_that_missed_a_strike_gets_the_strike_at_the_next_landing(chain):
    """Section 15's silent case: today MERGED_UNION, the strike absent."""
    v1 = V0.replace(Y, "~~" + Y + "~~", 1)
    v2 = v1 + "## Addendum 41\nlanded body\n"
    d, shas = chain([V0, v1, v2])
    write(d, V0 + PEER + "\n")                       # the copy missed v1
    r = CG.sync_worktree(d, PATH, v1, v2, history=(d, shas[1]))
    after = read(d)
    assert r.state in ("MERGED", "MERGED_UNION"), r
    assert "~~" + Y + "~~" in after and Y not in nb(after)
    assert holds(after, v2, [PEER])


def test_red_a_copy_behind_by_five_landings_is_brought_level(chain):
    texts = [V0]
    for j in range(6):
        texts.append(texts[-1] + f"## Addendum {41 + j}\nlanded body {j}\n")
    d, shas = chain(texts)
    write(d, texts[0] + PEER + "\n")                  # missed five landings
    r = CG.sync_worktree(d, PATH, texts[-2], texts[-1], history=(d, shas[-2]))
    after = read(d)
    assert r.state in ("MERGED", "MERGED_UNION"), r
    assert holds(after, texts[-1], [PEER])


def test_green_a_current_copy_syncs_byte_for_byte_as_without_history(chain):
    """H3's twin: a copy cut from the landing's parent; the walk changes nothing."""
    v1 = V0 + "## Addendum 41\nlanded body\n"
    v2 = v1 + "## Addendum 42\nanother landed body\n"
    d, shas = chain([V0, v1, v2])
    write(d, v1 + PEER + "\n")
    r0 = CG.sync_worktree(d, PATH, v1, v2)
    without = Path(d, PATH).read_bytes()
    write(d, v1 + PEER + "\n")
    r1 = CG.sync_worktree(d, PATH, v1, v2, history=(d, shas[1]))
    assert (r1.state, Path(d, PATH).read_bytes()) == (r0.state, without)
    assert holds(read(d), v2, [PEER])


def test_green_a_parent_that_does_not_touch_the_path_names_no_other_base(chain):
    """The walk's first commit is the path's last change at or before the parent:
    the parent's own text under another sha. The sync must name no other base
    (the first landing through the built route printed one on every path)."""
    v1 = V0 + "## Addendum 41\nlanded body\n"
    v2 = v1 + "## Addendum 42\nanother landed body\n"
    d, shas = chain([V0, v1])
    git(d, "commit", "-q", "--allow-empty", "-m", "touches nothing")
    parent = git(d, "rev-parse", "HEAD")
    write(d, v2)
    git(d, "add", PATH)
    git(d, "commit", "-q", "-m", "v2")
    write(d, v1 + PEER + "\n")
    r0 = CG.sync_worktree(d, PATH, v1, v2)
    without = Path(d, PATH).read_bytes()
    write(d, v1 + PEER + "\n")
    r = CG.sync_worktree(d, PATH, v1, v2, history=(d, parent))
    assert (r.state, r.detail, Path(d, PATH).read_bytes()) == (r0.state, "", without)


def test_green_a_lone_cr_line_read_two_ways_names_no_other_base(chain):
    """The route reads its texts in universal-newline mode (a lone CR splits the
    line), `git show` does not: the same blob read unequal, and the first build
    named a false base on the real ledger (eb36bc1b). Same blob, no other base."""
    v1 = V0 + "a line with a lone\rCR inside it\n## Addendum 41\nlanded body\n"
    v2 = v1 + "## Addendum 42\nanother landed body\n"
    d, _shas = chain([V0, v1])
    git(d, "commit", "-q", "--allow-empty", "-m", "touches nothing")
    parent = git(d, "rev-parse", "HEAD")
    Path(d, PATH).write_bytes(v2.encode("utf-8"))
    git(d, "add", PATH)
    git(d, "commit", "-q", "-m", "v2")
    universal = lambda t: t.replace("\r\n", "\n").replace("\r", "\n")   # how the route reads
    Path(d, PATH).write_bytes((v1 + PEER + "\n").encode("utf-8"))
    r = CG.sync_worktree(d, PATH, universal(v1), universal(v2), history=(d, parent))
    assert r.detail == "", r


def test_green_a_real_conflict_is_still_never_written_with_history(chain):
    """H4: the peer struck a line the commit edits differently."""
    v1 = V0 + "## Addendum 41\nlanded body\n"
    v2 = v1.replace(Y, Y + " EDITED BY THE COMMIT", 1)
    d, shas = chain([V0, v1, v2])
    copy = v1.replace(Y, "~~" + Y + "~~", 1) + PEER + "\n"
    write(d, copy)
    before = Path(d, PATH).read_bytes()
    r = CG.sync_worktree(d, PATH, v1, v2, history=(d, shas[1]))
    assert r.state == "CONFLICT" and Path(d, PATH).read_bytes() == before


def test_the_walk_takes_the_closest_base_ties_to_the_newer_and_stops(chain):
    texts = [V0]
    for j in range(8):
        texts.append(texts[-1] + f"## Addendum {41 + j}\nlanded body {j}\n")
    d, shas = chain(texts)
    sha, dist, walked = CG.closest_base(d, PATH, shas[-1], texts[-1], texts[3])
    assert (sha, dist) == (shas[3], 0)
    # a copy no walked commit is closer to than the parent: the parent, after `stop` more
    sha, dist, walked = CG.closest_base(d, PATH, shas[-1], texts[-1], texts[-1] + "x y z\n", stop=2)
    assert sha == shas[-1] and dist == 1 and walked == 3


def test_a_bad_history_falls_back_to_todays_base(chain):
    v1 = V0 + "## Addendum 41\nlanded body\n"
    v2 = v1 + "## Addendum 42\nanother\n"
    d, _shas = chain([V0, v1, v2])
    write(d, v1 + PEER + "\n")
    r = CG.sync_worktree(d, PATH, v1, v2, history=(d, "0" * 40))
    assert r.state in ("MERGED", "MERGED_UNION") and holds(read(d), v2, [PEER])


# ------------------------------------------------------------------ D3 --

def test_red_one_stray_write_during_the_merge_is_redone_not_left_raced(chain, monkeypatch):
    v1 = V0 + "## Addendum 41\nlanded body\n"
    v2 = v1 + "## Addendum 42\nanother\n"
    d, shas = chain([V0, v1, v2])
    write(d, v1 + PEER + "\n")
    real, state = CG._git, {"done": False}

    def racing(repo, *a, **k):
        if a and a[0] == "merge-file" and not state["done"]:
            state["done"] = True
            with open(os.path.join(d, PATH), "ab") as fh:
                fh.write(b"INJECTED BY AN UNLOCKED WRITER\n")
        return real(repo, *a, **k)
    monkeypatch.setattr(CG, "_git", racing)
    r = CG.sync_worktree(d, PATH, v1, v2, history=(d, shas[1]))
    assert r.state in ("MERGED", "MERGED_UNION"), r
    assert holds(read(d), v2, [PEER, "INJECTED BY AN UNLOCKED WRITER"])


def test_green_a_writer_that_never_stops_is_left_raced_after_two_redos(chain, monkeypatch):
    v1 = V0 + "## Addendum 41\nlanded body\n"
    v2 = v1 + "## Addendum 42\nanother\n"
    d, _shas = chain([V0, v1, v2])
    write(d, v1 + PEER + "\n")
    real, n = CG._git, {"merges": 0}

    def racing(repo, *a, **k):
        if a and a[0] == "merge-file" and "--diff3" not in a:    # one per attempt
            n["merges"] += 1
            with open(os.path.join(d, PATH), "ab") as fh:
                fh.write(f"WRITE {n['merges']}\n".encode())
        return real(repo, *a, **k)
    monkeypatch.setattr(CG, "_git", racing)
    r = CG.sync_worktree(d, PATH, v1, v2)
    assert r.state == "RACED" and n["merges"] == 1 + CG.SYNC_REDO


# ------------------------------------------------------------------ D2 --

def _untrimmed(base, side):
    c = collections.Counter()
    for tag, _i1, _i2, j1, j2 in difflib.SequenceMatcher(None, base, side, autojunk=False).get_opcodes():
        if tag in ("insert", "replace"):
            c.update(ln for ln in side[j1:j2] if ln.strip())
    return c


def test_the_trimmed_alignment_agrees_with_the_untrimmed_one():
    rng = random.Random(737)
    for _ in range(300):
        base = [f"line {rng.randrange(40)}" for _ in range(rng.randrange(0, 60))]
        side = list(base)
        for _ in range(rng.randrange(0, 6)):
            op = rng.choice(("ins", "del", "rep"))
            i = rng.randrange(len(side) + 1)
            if op == "ins" or not side:
                side.insert(i, f"new {rng.randrange(40)}")
            elif op == "del":
                side.pop(min(i, len(side) - 1))
            else:
                side[min(i, len(side) - 1)] = f"rep {rng.randrange(40)}"
        assert CG._added(base, side) == _untrimmed(base, side)


def test_the_trimmed_alignment_is_fast_on_a_ledger_sized_append():
    import time
    base = [f"## Addendum {n} body text that is long" for n in range(60000)]
    side = base + ["a new addendum"]
    t = time.perf_counter()
    assert CG._added(base, side) == collections.Counter({"a new addendum": 1})
    assert time.perf_counter() - t < 2.0


# ------------------------------------------------------------------ D4 --

def test_red_a_worktree_landing_that_cannot_sync_the_shared_copy_records_what_it_lacks(
        chain, monkeypatch, tmp_path):
    v1 = V0 + "## Addendum 41\nlanded body\n"
    v2 = v1 + "## Addendum 42\nCOMMITTED LINE THE SHARED COPY LACKS\n"
    main, shas = chain([V0, v1, v2])
    write(main, v1 + PEER + "\n")
    monkeypatch.setattr(SC, "bring_shared_path",
                        lambda m, p, new, texts: ("CONFLICT", "planted"))
    monkeypatch.setattr(SC, "sync_index", lambda m, paths: None)
    wt = str(tmp_path / "not_a_worktree")
    os.makedirs(wt)
    lines = SC.after_worktree_landing(wt, main, [PATH], shas[2], {PATH: (v1, v2)})
    import json
    rec = json.loads(Path(CG._stale_file(main, PATH)).read_text(encoding="utf-8"))
    recorded = [ln for e in rec["entries"] for ln in e["lines"]]
    assert "COMMITTED LINE THE SHARED COPY LACKS" in recorded, (lines, rec)
    # and the shared tree's next working-tree commit dropping it is refused as UNSYNCED
    hits = CG.unsynced_hits(main, PATH, read(main))
    assert hits and hits[0].signature == "UNSYNCED" and hits[0].commit == shas[2]


def test_green_a_worktree_landing_that_syncs_records_nothing(chain, monkeypatch, tmp_path):
    v1 = V0 + "## Addendum 41\nlanded body\n"
    v2 = v1 + "## Addendum 42\nCOMMITTED LINE\n"
    main, shas = chain([V0, v1, v2])
    write(main, v1 + PEER + "\n")
    monkeypatch.setattr(SC, "sync_index", lambda m, paths: None)
    wt = str(tmp_path / "not_a_worktree")
    os.makedirs(wt)
    SC.after_worktree_landing(wt, main, [PATH], shas[2], {PATH: (v1, v2)})
    assert holds(read(main), v2, [PEER])
    assert not os.path.isfile(CG._stale_file(main, PATH))
