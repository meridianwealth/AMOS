"""F21 / CL-1069: the addendum number issuer and the ledger landing's rebase.

Plants (RED on HEAD before the build, where `addendum_number` did not exist and the route renumbered by hand) and
their healthy twins on the same path. research/R-CL1069-addendum-number-race.md.
"""
from __future__ import annotations

import json
import threading

import pytest

from adaptive_apex.governance import addendum_number as AN
from adaptive_apex.governance import ledger_stage as LSTG

HEAD = ("# Ledger\n\n## Addendum 1621 — a\r\nbody a\r\nRULINGS: none\r\nFILES. x\r\n\r\n"
        "## Addendum 1622 — b\nbody b\nRULINGS: none\nFILES. y\n")


def _block(n: int, who: str) -> str:
    return f"\n## Addendum {n} — {who}\nbody {who}\nRULINGS: none\nFILES. {who}\n"


# --------------------------------------------------------------------- issuing

def test_plant_two_sessions_reading_the_newest_by_hand_collide():
    """RED plant: today's practice. Both read 1622 and write 1623; the second landing is a new duplicate."""
    n_a = max(AN.ledger_numbers(HEAD)) + 1
    n_b = max(AN.ledger_numbers(HEAD)) + 1
    landed = HEAD + _block(n_a, "A")
    v = LSTG.prove_stageable(landed, landed + _block(n_b, "B"), mine=[n_b])
    assert not v.ok and v.new_duplicates == (1623,)


def test_twin_two_sessions_taking_numbers_never_collide(tmp_path):
    store = tmp_path / "numbers.jsonl"
    n_a = AN.take(store, HEAD, "A", at="t1")
    n_b = AN.take(store, HEAD, "B", at="t2")
    assert (n_a, n_b) == (1623, 1624)
    landed = HEAD + _block(n_a, "A")
    assert LSTG.prove_stageable(landed, landed + _block(n_b, "B"), mine=[n_b]).ok


def test_concurrent_takes_issue_distinct_numbers(tmp_path):
    store = tmp_path / "numbers.jsonl"
    got, errs = [], []

    def worker(i):
        try:
            got.append(AN.take(store, HEAD, f"S{i}", at=f"t{i}"))
        except Exception as exc:          # pragma: no cover - reported below
            errs.append(exc)

    ts = [threading.Thread(target=worker, args=(i,)) for i in range(12)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    assert not errs
    assert sorted(got) == list(range(1623, 1635))


def test_a_released_number_is_never_reissued(tmp_path):
    store = tmp_path / "numbers.jsonl"
    n = AN.take(store, HEAD, "A", at="t1")
    AN.release(store, n, "A", at="t2", why="abandoned")
    assert AN.take(store, HEAD, "B", at="t3") == n + 1
    states = {r["n"]: r["state"] for r in AN.status(AN.read_rows(store), HEAD)}
    assert states == {n: AN.RELEASED, n + 1: AN.OPEN}


def test_release_by_another_session_is_refused(tmp_path):
    store = tmp_path / "numbers.jsonl"
    n = AN.take(store, HEAD, "A", at="t1")
    with pytest.raises(AN.Refused):
        AN.release(store, n, "B", at="t2", why="not mine")


def test_the_issuer_never_goes_below_the_line(tmp_path):
    store = tmp_path / "numbers.jsonl"
    AN.take(store, HEAD, "A", at="t1")                    # 1623
    moved = HEAD + _block(1623, "A") + _block(1630, "hand")
    assert AN.take(store, moved, "B", at="t2") == 1631


def test_take_needs_a_session(tmp_path):
    with pytest.raises(AN.Refused):
        AN.take(tmp_path / "n.jsonl", HEAD, "", at="t")


def test_a_torn_store_line_is_skipped(tmp_path):
    store = tmp_path / "numbers.jsonl"
    store.write_text(json.dumps({"act": "take", "n": 1640, "session": "A"}) + "\n{torn\n", encoding="utf-8")
    assert AN.next_number(HEAD, AN.read_rows(store)) == 1641


# --------------------------------------------------------------- landing reading

def test_plant_a_hand_picked_number_another_session_holds_is_refused(tmp_path):
    store = tmp_path / "numbers.jsonl"
    AN.take(store, HEAD, "A", at="t1")                    # A holds 1623
    new = HEAD + _block(1623, "B")
    reasons = AN.landing_reasons(HEAD, new, "B", AN.read_rows(store))
    assert len(reasons) == 1 and "HELD by A" in reasons[0]


def test_twin_the_holder_lands_its_own_number(tmp_path):
    store = tmp_path / "numbers.jsonl"
    AN.take(store, HEAD, "A", at="t1")
    new = HEAD + _block(1623, "A")
    rows = AN.read_rows(store)
    assert AN.landing_reasons(HEAD, new, "A", rows) == []
    assert AN.landing_notes(HEAD, new, "A", rows) == []


def test_an_unissued_number_lands_with_a_hint_only():
    new = HEAD + _block(1623, "B")
    assert AN.landing_reasons(HEAD, new, "B", []) == []
    assert len(AN.landing_notes(HEAD, new, "B", [])) == 1


def test_a_released_number_held_by_nobody_is_not_refused(tmp_path):
    store = tmp_path / "numbers.jsonl"
    n = AN.take(store, HEAD, "A", at="t1")
    AN.release(store, n, "A", at="t2", why="abandoned")
    assert AN.landing_reasons(HEAD, HEAD + _block(n, "B"), "B", AN.read_rows(store)) == []


# ----------------------------------------------------------------------- rebase

B = HEAD.encode("utf-8")


def test_plant_a_ledger_built_on_a_moved_line_drops_the_peers_block():
    """RED plant: landing `mine` as built would drop the peer's 1623, which the stager refuses."""
    head = B + _block(1623, "peer").encode()
    mine = B + _block(1624, "me").encode()
    v = LSTG.prove_stageable(head.decode(), mine.decode(), mine=[1624])
    assert not v.ok and v.lost


def test_twin_rebase_appends_mine_after_the_peers_block():
    head = B + _block(1623, "peer").encode()
    mine = B + _block(1624, "me").encode()
    r = AN.rebase(B, mine, head)
    assert r.kind == "APPENDED"
    assert r.data == head + _block(1624, "me").encode()
    assert LSTG.prove_stageable(head.decode(), r.data.decode(), mine=[1624]).ok


def test_rebase_carries_a_dated_note_inside_an_existing_block():
    head = B + _block(1623, "peer").encode()
    mine = B.replace(b"body a\r\n", b"body a\r\n*Dated note under 1621:* corrected.\r\n")
    r = AN.rebase(B, mine, head)
    assert r.kind == "MERGED"
    assert b"*Dated note under 1621:* corrected.\r\n" in r.data and r.data.endswith(_block(1623, "peer").encode())
    assert LSTG.prove_stageable(head.decode(), r.data.decode(), notes_under=[1621]).ok


def test_rebase_keeps_every_byte_of_mixed_line_endings():
    head = B + _block(1623, "peer").encode()
    mine = B + _block(1624, "me").encode().replace(b"\n", b"\r\n")
    r = AN.rebase(B, mine, head)
    assert r.data.startswith(head) and r.data.endswith(_block(1624, "me").encode().replace(b"\n", b"\r\n"))


def test_rebase_refuses_an_overlap_with_the_peers_strike():
    head = B.replace(b"body a\r\n", b"~~body a~~ body A\r\n")
    mine = B.replace(b"body a\r\n", b"body a\r\n*Dated note:* x\r\n")
    r = AN.rebase(B, mine, head)
    assert r.kind == "REFUSED" and r.data is None


def test_two_notes_at_one_point_land_the_lines_note_first():
    peer = B.replace(b"body a\r\n", b"body a\r\nPEER note, landed first.\r\n")
    mine = B.replace(b"body a\r\n", b"body a\r\nMY note, landing second.\r\n")
    r = AN.rebase(B, mine, peer)
    assert r.kind == "MERGED"
    assert b"PEER note, landed first.\r\nMY note, landing second.\r\n" in r.data
    assert b"<<<<<<<" not in r.data and b"=======" not in r.data


def test_insertions_only_refuses_a_conflict_with_a_base_section():
    merged = (b"a\n<<<<<<< cl1069-head\nX\n||||||| cl1069-base\nold\n=======\nY\n>>>>>>> cl1069-mine\nb\n")
    assert AN._insertions_only(merged) is None
    clean = merged.replace(b"old\n", b"")
    assert AN._insertions_only(clean) == b"a\nX\nY\nb\n"


def test_rebase_on_an_unmoved_line_is_the_callers_bytes():
    mine = B + b"x\n"
    assert AN.rebase(B, mine, B) == AN.Rebase(mine, "UNMOVED")


def test_the_proof_refuses_a_merge_that_moved_other_lines():
    head = B + _block(1623, "peer").encode()
    mine = B + _block(1624, "me").encode()
    bad = head.replace(b"body peer\n", b"") + _block(1624, "me").encode()
    assert AN._proved(B, mine, head, bad) is not None
    assert AN._proved(B, mine, head, head + _block(1624, "me").encode()) is None


def test_rebase_onto_a_line_ending_without_a_newline():
    base = b"## Addendum 1\nRULINGS: none\nFILES. a\n"
    head = base + b"\n## Addendum 2\nRULINGS: none\nFILES. b"      # no final newline
    mine = base + b"\n## Addendum 3\nRULINGS: none\nFILES. c\n"
    r = AN.rebase(base, mine, head)
    assert r.kind == "APPENDED" and r.data == head + b"\n" + mine[len(base):]


# ------------------------------------------------- the route, end to end (F192 / CL-1069)
# Real git in a throwaway repository, driven through `tools/safe_commit.py`'s own `main`; nothing in this tree
# is written. The shape is A13's loss (CL-1061): a peer lands between this session's build and its commit.

import contextlib  # noqa: E402
import io  # noqa: E402
import os  # noqa: E402
import subprocess  # noqa: E402
from pathlib import Path  # noqa: E402

from adaptive_apex.governance import git_env  # noqa: E402
from adaptive_apex.governance import safe_commit as SC  # noqa: E402
from tools import addendum_number as TAN  # noqa: E402
from tools import safe_commit as TSC  # noqa: E402

L = "MILESTONE_LEDGER.md"
SEED = "# Ledger\n\n## Addendum 10 — seed\r\nbody seed\r\nRULINGS: none\r\nFILES. seed\r\n"


def _git(d, *a):
    return subprocess.run(["git", *a], cwd=d, capture_output=True, text=True, encoding="utf-8",
                          env=git_env.scrubbed(), check=True).stdout.strip()


@pytest.fixture
def repo(tmp_path):
    d = str(tmp_path / "r")
    os.makedirs(d)
    for a in (("init", "-q", "-b", "main"), ("config", "user.email", "t@t"), ("config", "user.name", "t"),
              ("config", "core.autocrlf", "false"), ("config", "commit.gpgsign", "false")):
        _git(d, *a)
    Path(d, L).write_bytes(SEED.encode())
    _git(d, "add", "-A")
    _git(d, "commit", "-q", "-m", "seed")
    Path(d, ".git", "claims.jsonl").touch()
    return d


def _tool(d, *args, session="s1"):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = TSC.main(["--claims", os.path.join(d, ".git", "claims.jsonl"), "--session", session,
                         "--repo", d, *args], repo=d)
    return code, buf.getvalue()


def _mine(d, base_bytes: bytes, n: int, who: str) -> str:
    f = os.path.join(d, ".git", f"mine-{who}")
    Path(f).write_bytes(base_bytes + _block(n, who).encode())
    return f


def _peer_lands(d, n: int):
    """A peer's addendum lands through the route, moving the line."""
    head = SC.raw_blob(d, f"HEAD:{L}")
    f = _mine(d, head, n, "peer")
    code, out = _tool(d, "-m", f"peer {n}", "--blob", f"{L}={f}", "--base", SC.rev(d, "HEAD"),
                      "--mine", str(n), session="peer")
    assert code == 0, out


def test_plant_a_peer_landing_after_my_build_no_longer_refuses_my_ledger(repo):
    """RED on HEAD before the build: "changed since your base ... rebuild it on the current HEAD". Now the route
    re-applies my block onto the moved line, and both blocks land, the peer's first."""
    base = SC.rev(repo, "HEAD")
    f = _mine(repo, SEED.encode(), 12, "me")
    _peer_lands(repo, 11)
    code, out = _tool(repo, "-m", "mine 12", "--blob", f"{L}={f}", "--base", base, "--mine", "12")
    assert code == 0, out
    assert "REBASED (APPENDED)" in out
    landed = SC.raw_blob(repo, f"HEAD:{L}")
    assert landed == SEED.encode() + _block(11, "peer").encode() + _block(12, "me").encode()


def test_twin_an_unmoved_line_lands_my_bytes_without_a_rebase(repo):
    base = SC.rev(repo, "HEAD")
    f = _mine(repo, SEED.encode(), 12, "me")
    code, out = _tool(repo, "-m", "mine 12", "--blob", f"{L}={f}", "--base", base, "--mine", "12")
    assert code == 0, out
    assert "REBASED" not in out
    assert SC.raw_blob(repo, f"HEAD:{L}") == Path(f).read_bytes()


def test_plant_a_peer_landing_between_my_dry_run_and_my_commit(repo):
    """The pin binds my OWN bytes, so the peer's landing in between neither refuses nor re-asks the review."""
    base = SC.rev(repo, "HEAD")
    f = _mine(repo, SEED.encode(), 12, "me")
    code, out = _tool(repo, "--dry-run", "--blob", f"{L}={f}", "--base", base, "--mine", "12")
    assert code == 0, out
    _peer_lands(repo, 11)
    code, out = _tool(repo, "-m", "mine 12", "--blob", f"{L}={f}", "--base", base, "--mine", "12")
    assert code == 0, out
    assert "CHANGED since your dry run" not in out


def test_twin_my_bytes_changed_after_the_dry_run_are_still_refused(repo):
    base = SC.rev(repo, "HEAD")
    f = _mine(repo, SEED.encode(), 12, "me")
    _tool(repo, "--dry-run", "--blob", f"{L}={f}", "--base", base, "--mine", "12")
    _peer_lands(repo, 11)
    Path(f).write_bytes(SEED.encode() + _block(12, "me, edited after review").encode())
    code, out = _tool(repo, "-m", "mine 12", "--blob", f"{L}={f}", "--base", base, "--mine", "12")
    assert code == 1 and "CHANGED since your dry run" in out


def test_an_overlap_with_the_peers_change_is_refused_and_nothing_lands(repo):
    base = SC.rev(repo, "HEAD")
    f = os.path.join(repo, ".git", "mine-note")
    Path(f).write_bytes(SEED.encode().replace(b"body seed\r\n", b"body seed\r\n*Dated note:* mine\r\n"))
    peer = os.path.join(repo, ".git", "peer-strike")
    Path(peer).write_bytes(SEED.encode().replace(b"body seed\r\n", b"~~body seed~~ body SEED\r\n"))
    _git(repo, "update-index", "--add", "--cacheinfo",
         f"100644,{_git(repo, 'hash-object', '-w', peer)},{L}")
    _git(repo, "commit", "-q", "-m", "peer strike")
    head = SC.rev(repo, "HEAD")
    code, out = _tool(repo, "-m", "note", "--blob", f"{L}={f}", "--base", base, "--note-under", "10")
    assert code == 1 and "could not be re-applied" in out and "CL-1069" in out
    assert SC.rev(repo, "HEAD") == head


def test_plant_a_number_another_session_holds_is_refused_at_landing(repo):
    store = AN.store_path(repo)
    assert AN.take(store, SEED, "peer", at="2026-12-04T18:00:00Z") == 11
    f = _mine(repo, SEED.encode(), 11, "me")
    code, out = _tool(repo, "-m", "mine 11", "--blob", f"{L}={f}", "--base", SC.rev(repo, "HEAD"),
                      "--mine", "11")
    assert code == 1 and "addendum 11 is HELD by peer" in out


def test_twin_the_holder_of_a_number_lands_it(repo):
    store = AN.store_path(repo)
    assert AN.take(store, SEED, "s1", at="2026-12-04T18:00:00Z") == 11
    f = _mine(repo, SEED.encode(), 11, "me")
    code, out = _tool(repo, "-m", "mine 11", "--blob", f"{L}={f}", "--base", SC.rev(repo, "HEAD"),
                      "--mine", "11")
    assert code == 0, out
    assert "was not issued" not in out


def test_an_unissued_number_lands_with_the_hint(repo):
    f = _mine(repo, SEED.encode(), 11, "me")
    code, out = _tool(repo, "-m", "mine 11", "--blob", f"{L}={f}", "--base", SC.rev(repo, "HEAD"),
                      "--mine", "11")
    assert code == 0 and "addendum 11 was not issued" in out


def test_a_worktree_ledger_rebased_onto_the_line_is_not_a_worktree_conflict(repo, tmp_path):
    """From a LINKED worktree: the line's ledger moved since the tree's HEAD. Without the per-path base the plan
    refuses under 28.F(ii); with the rebased blob and the line's head as its base it does not."""
    wt = str(tmp_path / "wt")
    _git(repo, "worktree", "add", "-q", "-b", "s/x", wt)
    Path(wt, L).write_bytes(SEED.encode() + _block(12, "me").encode())
    _peer_lands(repo, 11)
    claims = os.path.join(repo, ".git", "claims.jsonl")
    head = SC.rev(repo, "main")
    p = SC.plan(wt, [L], base=SC.rev(wt, "HEAD"), claims_ledger=claims, estate=False)
    assert any("changed on the working line" in r for r in p.reasons)          # today's refusal
    with __import__("tempfile").TemporaryDirectory() as td:
        blobs, bases, rb = TSC.ledger_rebase(wt, [L], {}, None, td)
        assert rb is not None and rb.kind == "APPENDED" and bases == {L: head}
        p = SC.plan(wt, [L], blobs=blobs, base=SC.rev(wt, "HEAD"), bases=bases, claims_ledger=claims,
                    estate=False)
        assert p.reasons == [], p.reasons
        assert SC.blob_text(wt, p.paths[0].blob).endswith(_block(11, "peer") + _block(12, "me"))


def test_the_tree_copy_is_brought_forward_only_when_it_is_exactly_my_change(repo, tmp_path):
    wt = str(tmp_path / "wt")
    _git(repo, "worktree", "add", "-q", "-b", "s/x", wt)
    mine = SEED.encode() + _block(12, "me").encode()
    Path(wt, L).write_bytes(mine)
    _peer_lands(repo, 11)
    landed = SEED.encode() + _block(11, "peer").encode() + _block(12, "me").encode()
    blob =os.path.join(repo, ".git", "landed")
    Path(blob).write_bytes(landed)
    tree_new = SC.git(repo, "hash-object", "-w", blob).stdout.strip()
    idx = os.path.join(repo, ".git", "tmpidx")
    env = {"GIT_INDEX_FILE": idx}
    SC.git(repo, "read-tree", "main", env=env)
    SC.git(repo, "update-index", "--add", "--cacheinfo", f"100644,{tree_new},{L}", env=env)
    tree = SC.git(repo, "write-tree", env=env).stdout.strip()
    new = SC.git(repo, "commit-tree", tree, "-p", "main", "-m", "landed").stdout.strip()
    rb = TSC.LedgerRebase("APPENDED", mine=mine, wc=os.path.join(wt, L))
    assert "replaced by the landed bytes" in TSC._ledger_forward(wt, rb, new)
    assert Path(wt, L).read_bytes() == landed
    Path(wt, L).write_bytes(mine + b"an uncommitted line of mine\n")
    rb2 = TSC.LedgerRebase("APPENDED", mine=mine, wc=os.path.join(wt, L))
    assert "left as it is" in TSC._ledger_forward(wt, rb2, new)
    assert Path(wt, L).read_bytes().endswith(b"an uncommitted line of mine\n")


def test_the_door_issues_from_the_working_line_and_lists_status(repo, capsys):
    assert TAN.main(["take", "--session", "s1", "--purpose", "x"], repo=repo, now="2026-12-04T18:00:00Z") == 0
    assert capsys.readouterr().out.splitlines()[0] == "11"
    assert TAN.main(["take", "--session", "s2"], repo=repo, now="2026-12-04T18:01:00Z") == 0
    assert capsys.readouterr().out.splitlines()[0] == "12"
    assert TAN.main(["release", "12", "--session", "s2", "--why", "abandoned"], repo=repo,
                    now="2026-12-04T18:02:00Z") == 0
    assert TAN.main(["status"], repo=repo) == 0
    out = capsys.readouterr().out
    assert "OPEN" in out and "RELEASED" in out
    assert TAN.main(["release", "11", "--session", "s2", "--why", "not mine"], repo=repo) == 1
