"""MONTE CARLO gate for the shared-copy sync (F119 / CL-737; research note
research/R-CL737-shared-ledger-copy-behind-head.md, section 15, pre-registered before the first run).

    py -3.14 scripts/mc_cl737.py              # seeds 7, 11 and 737, the PROTOTYPE arm
    py -3.14 scripts/mc_cl737.py --seed N     # plus a fresh seed
    py -3.14 scripts/mc_cl737.py --shipped    # after the build: the NEW arm is commit_guard.sync_worktree itself
    py -3.14 scripts/mc_cl737.py --timing     # H6 on the full ledger bytes (slow: today's arm takes ~60 s a run)

THE WORLD: real ledger history. Per seed, a window of W+1 consecutive ledger commits is chosen from the
NPOOL ledger commits before ANCHOR; each version is cut to its tail (the window's common head less KEEP
lines) and committed, in order, into a throwaway repository, so the base walk runs on real git. The
shared copy is a file in that repository's working tree, and each landing P_i -> P_i+1 is synced into it
by TODAY's `commit_guard.sync_worktree` and by the NEW design (D1 contained base on CONFLICT, D2 trimmed
alignment, D3 the whole sync under the appenders' lock with at most REDO redos on RACED).

SCENARIOS per landing (copy before the sync -> landing):
  S0  current + a peer's appended line
  S1  behind by one landing + a peer's line
  S2  behind by five landings + a peer's line
  S4  current + a peer's uncommitted strike of an old line + a peer's line
  S5  a REAL conflict: the peer strikes an old line, the landing edits the same line differently
  S3L a LOCKED appender writes during the merge
  S3U an UNLOCKED writer writes once during the merge
  S6  synthetic (note section 15): the copy missed a commit that STRUCK / DELETED a line, inserted a
      NOTE mid-file, or APPENDED, and is behind by 1 or 5 landings; scored on the missed change being
      PRESENT after the sync (today's arm returns MERGED_UNION without it for the first three)

D1 is the RESTATED one (note section 15): on EVERY sync, the base is the commit closest to the copy by
multiset distance, ties to the newer, walked from the landing's parent; K1 stops after STOP commits
without a closer one, and H8 checks K1's choice against the full K walk's.

PLANTS (RED) are today's arm on S1, S2, S3L, S3U and every S6 case.

DECISION RULE (pre-registered, section 15; every seed):
  H1  NEW loses no line: every non-blank line the copy held when the sync started, or that an injected
      writer added, and that the landing did not remove, is in the result as often; no conflict marker
      is ever written                                                          [hard]
  H2  NEW, S1 + S2 + S6: the result holds every committed line (by count) in >= 95% of cases
  H3  NEW equals TODAY byte for byte on S0 and S4 in 100% of cases
  H4  S5: neither arm writes (the copy's bytes are unchanged) in 100% of cases     [hard]
  H5  NEW, S3L and S3U: the result holds committed + the peer's + the injected line in >= 95%
  H6  (--timing) NEW on the full ledger, copy current and copy behind by one: <= 10 s each;
      H6b the K1 walk on the real ledger history <= 5 s (the full K=120 walk REPORTED, with the
      count of line-ending-only commits among the 120, which is K2's premise)
  H7  D2: trimmed and untrimmed `_added` agree on every (base, side) pair computed: >= 99%, each
      difference printed
  H8  K1's base equals the full walk's base in >= 99% of syncs
  S6 plants: today's arm holds the missed change in NO S6 case (RED)

CORRECTION 2026-11-18 (note section 17; the first run, at 800bc5ee, read RED on H1 only): H1's "that the
landing did not remove" is scored against the committed version the copy was CUT FROM, so a line a landing
the copy MISSED removed (and the repair rightly drops) is not counted lost. S6 already scored it so (b0);
S1 and S2 had been scored against texts[i]. Every one of the 19 lines the first run counted had copy 1,
landing base 0, committed 0. No threshold moves. Added: H1 PLANTS on every S1/S2 result: drop the peer's
line, and drop a line the copy's version and the commit both hold; both must be caught on every seed.
"""
from __future__ import annotations

import argparse
import collections
import contextlib
import difflib
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from adaptive_apex.governance import commit_guard as CG  # noqa: E402

SEEDS = (7, 11, 737)
ANCHOR = "bd8da1e2"          # the HEAD the research measured (note section 1)
NPOOL = 400                  # ledger commits the window is drawn from (chosen a priori)
W = 20                       # landings per window (chosen a priori: 15 scored landings after the 5 of S2)
KEEP = 1500                  # tail lines kept above the window's common head (chosen a priori)
K = 120                      # D1 walk bound, derived from data (note 14.3)
REDO = 2                     # D3 redo bound, chosen a priori (note 14.2)
PATH = "MILESTONE_LEDGER.md"
ARTIFACT = os.path.join("artifacts", "gate", "mc_cl737.json")

#: R-24 (Hussain, 2026-10-03; ledger addendum 549).
R24 = {
    "red": [
        "today's sync on a copy behind by one or five landings: CONFLICT, the copy stays behind",
        "today's sync with an appender writing during its merge: RACED, the copy stays behind",
        "today's sync on a copy that missed a mid-file strike, deletion or note: MERGED_UNION without it",
    ],
    "green": "D1 closest base on every sync (K1) + D2 trimmed alignment + D3 whole sync under the lock, redo <= 2",
    "decision": "build iff H1 and H4 hold on every seed (hard), H2 >= 95% and every S6 new case, H3 100%, "
                "H5 >= 95%, H7 >= 99%, H8 >= 99%; H6 <= 10 s and H6b <= 5 s on the full ledger, "
                "else D3 builds redo-only and the walk bound is revisited",
}


def git(repo, *a, data=None):
    # git_env (A9 via amos-assistant, 2026-11-18, test_git_env_census SCRATCH_UNSCRUBBED): a throwaway
    # repository is ceilinged at its own parent; ROOT (the history the windows are cut from) is scrubbed
    from adaptive_apex.governance import git_env
    env = git_env.scrubbed() if os.path.abspath(repo) == os.path.abspath(ROOT) else git_env.scratch_env(repo)
    r = subprocess.run(["git", "-C", repo, *a], input=data, capture_output=True, env=env)
    if r.returncode not in (0, 1):
        raise RuntimeError(f"git {a[0]}: {r.stderr.decode('utf-8', 'replace')[:200]}")
    return r.stdout.decode("utf-8", "replace")


def nb_counter(text):
    return collections.Counter(ln for ln in text.split("\n") if ln.strip())


# ---------------------------------------------------------------------------
# D2 — the trimmed alignment (CL-755's head/tail trim, the middle unchanged)
# ---------------------------------------------------------------------------

UNTRIMMED_ADDED = CG._added
H7 = {"pairs": 0, "diff": []}


def trimmed_added(base, side):
    lo = 0
    while lo < len(base) and lo < len(side) and base[lo] == side[lo]:
        lo += 1
    hi = 0
    while hi < len(base) - lo and hi < len(side) - lo and base[-1 - hi] == side[-1 - hi]:
        hi += 1
    c = collections.Counter()
    for tag, _i1, _i2, j1, j2 in difflib.SequenceMatcher(
            None, base[lo:len(base) - hi], side[lo:len(side) - hi], autojunk=False).get_opcodes():
        if tag in ("insert", "replace"):
            c.update(ln for ln in side[lo + j1:lo + j2] if ln.strip())
    return c


def checked_added(base, side):
    """D2 under test, and H7: compare with the untrimmed alignment on every pair (small tails only)."""
    t = trimmed_added(base, side)
    if CHECK_H7:
        H7["pairs"] += 1
        u = UNTRIMMED_ADDED(base, side)
        if u != t:
            H7["diff"].append({"untrimmed_minus_trimmed": list((u - t).items())[:3],
                               "trimmed_minus_untrimmed": list((t - u).items())[:3]})
    return t


CHECK_H7 = True


# ---------------------------------------------------------------------------
# D1 — the contained base
# ---------------------------------------------------------------------------

STOP = 20                    # K1: stop after this many walked commits without a closer one (chosen a priori)


def walk_diffs(repo, path, parent, k):
    """[(sha, added Counter, removed Counter)] newest first, from ONE `git log -p -U0` (CR folded)."""
    out = git(repo, "log", "-p", "-U0", "--no-color", "--format=@@COMMIT %H", f"-{k}", parent, "--", path)
    res, cur = [], None
    for ln in out.replace("\r\n", "\n").split("\n"):
        if ln.startswith("@@COMMIT "):
            cur = (ln.split()[1], collections.Counter(), collections.Counter())
            res.append(cur)
        elif cur is None or ln.startswith("+++") or ln.startswith("---"):
            continue
        elif ln.startswith("+") and ln[1:].strip():
            cur[1][ln[1:]] += 1
        elif ln.startswith("-") and ln[1:].strip():
            cur[2][ln[1:]] += 1
    return res


def closest_base(repo, path, parent, parent_txt, ours_txt, k=K, stop=None):
    """D1 restated (note section 15): the commit C, from `parent` back (at most k), whose non-blank line
    multiset is CLOSEST to the copy, sum_l |copy[l] - C[l]|; ties to the newer. The distance is kept
    incrementally: each walked commit's diff touches only its own lines. With `stop` (K1), the walk ends
    after `stop` commits without a strictly closer one. Returns (sha, distance, walked)."""
    ours = nb_counter(ours_txt)
    counts = nb_counter(parent_txt)
    dist = sum(abs(ours[l] - counts[l]) for l in set(ours) | set(counts))
    best, best_d, since, walked = None, None, 0, 0
    for sha, add, rem in walk_diffs(repo, path, parent, k):
        walked += 1
        if best_d is None or dist < best_d:
            best, best_d, since = sha, dist, 0
        else:
            since += 1
            if stop and since >= stop:
                break
        for l in set(add) | set(rem):              # move to sha^: undo sha's diff
            before = abs(ours[l] - counts[l])
            counts[l] += rem[l] - add[l]
            dist += abs(ours[l] - counts[l]) - before
    return best, best_d, walked


# ---------------------------------------------------------------------------
# the two arms
# ---------------------------------------------------------------------------

def today(repo, path, base_txt, committed_txt, parent, **_):
    # CORRECTION 2026-11-18 (note section 19): after the build, the shipped function REDOES on
    # RACED by default, so TODAY's arm passes redo=0 (and no history) to stay the pre-build sync.
    # Without it the S3L plant read GREEN under --shipped: the plant measured the build, not today.
    import inspect
    if "redo" in inspect.signature(CG.sync_worktree).parameters:
        return CG.sync_worktree(repo, path, base_txt, committed_txt, lock_timeout=5, redo=0)
    return CG.sync_worktree(repo, path, base_txt, committed_txt, lock_timeout=5)


WALKS = []                   # (K1 choice, full-walk choice, walked) per sync, for H8


def new_proto(repo, path, base_txt, committed_txt, parent, stop=STOP):
    """D1 (restated) + D2 + D3, prototyped over the shipped functions."""
    full = os.path.join(repo, path)
    orig_added, orig_wants = CG._added, CG._wants_lock
    CG._added = checked_added
    psha = git(repo, "rev-parse", parent).strip()
    try:
        locked = orig_wants(full)
        with (CG.sidecar_lock(full, 5) if locked else contextlib.nullcontext()):
            CG._wants_lock = lambda _f: False          # D3: the outer lock is held; no second take
            for _attempt in range(REDO + 1):
                ours = open(full, "rb").read().decode("utf-8").replace("\r\n", "\n")
                sha, _d, walked = closest_base(repo, path, psha, base_txt, ours, stop=stop)
                if CHECK_H7:                           # H8: K1's choice against the full walk's
                    WALKS.append((sha, closest_base(repo, path, psha, base_txt, ours)[0], walked))
                b = base_txt if sha in (None, psha) else git(repo, "show", f"{sha}:{path}").replace("\r\n", "\n")
                r = CG.sync_worktree(repo, path, b, committed_txt, lock_timeout=5)
                if r.state != "RACED":
                    return r
            return r
    finally:
        CG._added, CG._wants_lock = orig_added, orig_wants


def new_shipped(repo, path, base_txt, committed_txt, parent, **_):
    """After the build: the shipped function, given the history it walks."""
    return CG.sync_worktree(repo, path, base_txt, committed_txt, lock_timeout=5,
                            history=(repo, parent))


# ---------------------------------------------------------------------------
# race injection (S3): a writer during the first `git merge-file`
# ---------------------------------------------------------------------------

@contextlib.contextmanager
def inject(full, line, locked):
    from adaptive_apex.governance.locked_append import _lock, _unlock
    orig = CG._git
    state = {"done": False, "deferred": False}

    def hooked(repo, *a, **kw):
        if a and a[0] == "merge-file" and not state["done"]:
            state["done"] = True
            if locked:
                with open(full + ".lock", "a+b") as lk:
                    try:
                        _lock(lk)
                    except OSError:
                        state["deferred"] = True       # the sync holds it: the appender waits
                    else:
                        with open(full, "ab") as fh:
                            fh.write((line + "\n").encode())
                        _unlock(lk)
            else:
                with open(full, "ab") as fh:
                    fh.write((line + "\n").encode())
        return orig(repo, *a, **kw)
    CG._git = hooked
    try:
        yield state
    finally:
        CG._git = orig
        if state["deferred"]:                         # the waiting appender writes after the sync
            with open(full, "ab") as fh:
                fh.write((line + "\n").encode())


# ---------------------------------------------------------------------------
# the world
# ---------------------------------------------------------------------------

def window(seed):
    rng = random.Random(seed)
    pool = git(ROOT, "log", "--format=%H", f"-{NPOOL}", ANCHOR, "--", PATH).split()[::-1]
    end = rng.randrange(W + 1, len(pool))
    shas = pool[end - W - 1:end]
    texts = [git(ROOT, "show", f"{s}:{PATH}").replace("\r\n", "\n") for s in shas]
    lines = [t.split("\n") for t in texts]
    head = 0
    while all(head < len(x) for x in lines) and len({x[head] for x in lines}) == 1:
        head += 1
    cut = max(0, head - KEEP)
    return shas, ["\n".join(x[cut:]) for x in lines], rng


def build_repo(texts):
    d = tempfile.mkdtemp(prefix="mc_cl737_")
    git(d, "init", "-q")
    git(d, "config", "user.email", "mc@local")
    git(d, "config", "user.name", "mc")
    git(d, "config", "core.autocrlf", "false")
    commits = []
    for i, t in enumerate(texts):
        with open(os.path.join(d, PATH), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(t)
        git(d, "add", PATH)
        git(d, "commit", "-q", "-m", f"v{i}")
        commits.append(git(d, "rev-parse", "HEAD").strip())
    return d, commits


def set_copy(d, text):
    with open(os.path.join(d, PATH), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def read_copy(d):
    return open(os.path.join(d, PATH), "rb").read().decode("utf-8").replace("\r\n", "\n")


def lost_lines(before, base, committed, after, injected=()):
    """H1: lines the copy held (or a writer added) that the landing did not remove, missing from `after`."""
    need = nb_counter(before)
    need.update(ln for ln in injected)
    removed = nb_counter(base) - nb_counter(committed)
    have = nb_counter(after)
    return sum(max(0, k - removed[l] - have[l]) for l, k in need.items())


def h1_plants(before, version, committed, after, peer):
    """CORRECTION 2026-11-18 (note section 17): the corrected H1 must still CATCH a loss. Two plants on
    NEW's own result: the peer's line dropped, and one line the copy's version AND the commit both
    hold dropped. Each must count >= 1 lost line; 'caught' is counted per plant."""
    c = collections.Counter()
    a = after.split("\n")
    if peer in a:
        x = list(a)
        x.remove(peer)
        c["peer_caught" if lost_lines(before, version, committed, "\n".join(x)) else "peer_MISSED"] += 1
    keep = nb_counter(version) & nb_counter(committed) & nb_counter(before)
    kept = next((ln for ln in a if keep[ln] and ln != peer), None)
    if kept is not None:
        x = list(a)
        x.remove(kept)
        c["kept_caught" if lost_lines(before, version, committed, "\n".join(x)) else "kept_MISSED"] += 1
    return c


def holds(after, committed, extra=()):
    want = nb_counter(committed)
    want.update(extra)
    have = nb_counter(after)
    return all(have[l] >= k for l, k in want.items())


def run_arm(arm, d, commits, texts, i, copy_text, **kw):
    set_copy(d, copy_text)
    before = read_copy(d)
    r = arm(d, PATH, texts[i], texts[i + 1], commits[i], **kw)
    return r, before, read_copy(d)


def run_seed(seed, new_arm):
    shas, texts, rng = window(seed)
    d, commits = build_repo(texts)
    out = collections.defaultdict(lambda: collections.Counter())
    lost = 0
    markers = 0
    try:
        for i in range(5, W):
            peer = f"PEER UNCOMMITTED NOTE seed {seed} landing {i}"
            old = [ln for ln in texts[i].split("\n")[: len(texts[i].split("\n")) // 2] if len(ln.strip()) > 20]
            victim = rng.choice(old) if old else None
            cases = {
                "S0": texts[i] + "\n" + peer + "\n",
                "S1": texts[i - 1] + "\n" + peer + "\n",
                "S2": texts[i - 5] + "\n" + peer + "\n",
            }
            if victim:
                cases["S4"] = texts[i].replace(victim, "~~" + victim + "~~", 1) + "\n" + peer + "\n"
            # CORRECTION 2026-11-18 (note section 17): H1 scores each copy against the committed
            # version it was cut from, as S6 already does with b0. Before this, S1 and S2 were scored
            # against texts[i], so a line a MISSED landing removed, which the repair rightly drops,
            # read as lost (19 lines over seeds 7 and 31117, every one with copy 1, base 0, committed 0).
            version = {"S0": texts[i], "S1": texts[i - 1], "S2": texts[i - 5], "S4": texts[i]}
            res = {}
            for name, copy_text in cases.items():
                for arm_name, arm in (("today", today), ("new", new_arm)):
                    r, before, after = run_arm(arm, d, commits, texts, i, copy_text)
                    res[(name, arm_name)] = after
                    out[f"{name}.{arm_name}"][r.state] += 1
                    ok = holds(after, texts[i + 1], [peer])
                    out[f"{name}.{arm_name}"]["holds_all" if ok else "behind"] += 1
                    if arm_name == "new":
                        lost += lost_lines(before, version[name], texts[i + 1], after)
                        markers += after.count("<<<<<<<") + after.count(">>>>>>>")
                        if name in ("S1", "S2"):
                            out["H1plant"].update(h1_plants(before, version[name], texts[i + 1], after, peer))
            for name in ("S0", "S4"):
                if name in cases:
                    out["H3"]["equal" if res[(name, "today")] == res[(name, "new")] else "differ"] += 1
            # S5: a real conflict
            if victim and victim in texts[i + 1]:
                theirs = texts[i + 1].replace(victim, victim + " EDITED BY THE COMMIT", 1)
                copy_text = cases["S4"]
                for arm_name, arm in (("today", today), ("new", new_arm)):
                    set_copy(d, copy_text)
                    before = open(os.path.join(d, PATH), "rb").read()
                    r = arm(d, PATH, texts[i], theirs, commits[i])
                    after = open(os.path.join(d, PATH), "rb").read()
                    out[f"S5.{arm_name}"]["unchanged" if after == before else "WROTE"] += 1
            # S3: a writer during the merge
            for name, locked in (("S3L", True), ("S3U", False)):
                inj = f"INJECTED {name} seed {seed} landing {i}"
                for arm_name, arm in (("today", today), ("new", new_arm)):
                    set_copy(d, cases["S0"])
                    before = read_copy(d)
                    full = os.path.join(d, PATH)
                    with inject(full, inj, locked):
                        r = arm(d, PATH, texts[i], texts[i + 1], commits[i])
                    after = read_copy(d)
                    out[f"{name}.{arm_name}"][r.state] += 1
                    ok = holds(after, texts[i + 1], [peer, inj])
                    out[f"{name}.{arm_name}"]["holds_all" if ok else "behind"] += 1
                    if arm_name == "new":
                        lost += lost_lines(before, texts[i], texts[i + 1], after, [inj])
                        markers += after.count("<<<<<<<")
        # S6 (widened, note section 15): the copy missed a commit that struck / deleted / inserted a note
        # mid-file / appended, behind by 1 or 5 landings; scored on whether the MISSED CHANGE is present
        b0 = texts[W - 3]
        b0l = b0.split("\n")
        y = next(ln for ln in b0l[len(b0l) // 3:] if len(ln.strip()) > 20 and b0l.count(ln) == 1)
        z = next(ln for ln in b0l[len(b0l) // 2:] if len(ln.strip()) > 20 and b0l.count(ln) == 1 and ln != y)
        note = f"A DATED NOTE INSIDE AN OLD BLOCK seed {seed}"
        app = f"A MISSED ADDENDUM BODY seed {seed}"
        changes = {"strike": lambda t: t.replace(y, "~~" + y + "~~", 1),
                   "delete": lambda t: t.replace(y + "\n", "", 1),
                   "midnote": lambda t: t.replace(z + "\n", z + "\n" + note + "\n", 1),
                   "append": lambda t: t + app + "\n"}
        present = {"strike": lambda a: ("~~" + y + "~~") in a and y not in nb_counter(a),
                   "delete": lambda a: y not in nb_counter(a),
                   "midnote": lambda a: note in a,
                   "append": lambda a: app in a}
        for kind, ch in changes.items():
            for behind in (1, 5):
                chain = [b0, ch(b0)]
                for j in range(behind):
                    chain.append(chain[-1] + f"LANDED BLOCK {j} seed {seed}\n")
                e, ecommits = build_repo(chain)            # copy = b0; landing chain[-2] -> chain[-1]
                try:
                    peer = f"PEER S6 {kind} {behind} seed {seed}"
                    for arm_name, arm in (("today", today), ("new", new_arm)):
                        set_copy(e, b0 + "\n" + peer + "\n")
                        before = read_copy(e)
                        r = arm(e, PATH, chain[-2], chain[-1], ecommits[-2])
                        after = read_copy(e)
                        key = f"S6{kind}{behind}.{arm_name}"
                        out[key][r.state] += 1
                        ok = present[kind](after) and holds(after, chain[-1], [peer])
                        out[key]["holds_all" if ok else "behind"] += 1
                        if arm_name == "new":
                            lost += lost_lines(before, b0, chain[-1], after)
                            markers += after.count("<<<<<<<")
                finally:
                    shutil.rmtree(e, ignore_errors=True)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    return {"window": [shas[0][:9], shas[-1][:9]], "counts": {k: dict(v) for k, v in out.items()},
            "lost_lines_new": lost, "conflict_markers_new": markers}


def share(c, key):
    n = c.get("holds_all", 0) + c.get("behind", 0)
    return (c.get(key, 0) / n) if n else None


def verdict(res):
    fails = []
    for seed, r in res.items():
        c = r["counts"]
        if r["lost_lines_new"] or r["conflict_markers_new"]:
            fails.append(f"seed {seed}: H1 lost {r['lost_lines_new']} line(s), {r['conflict_markers_new']} marker(s)")
        hp = c.get("H1plant", {})                     # CORRECTION 2026-11-18: the H1 plants must be caught
        if hp.get("peer_MISSED") or hp.get("kept_MISSED") or not hp.get("peer_caught") or not hp.get("kept_caught"):
            fails.append(f"seed {seed}: H1 plant not caught {hp}")
        for s in ("S1", "S2"):
            v = share(c.get(f"{s}.new", {}), "holds_all")
            if v is None or v < 0.95:
                fails.append(f"seed {seed}: H2 {s}.new holds-all {v}")
        for kind in ("strike", "delete", "midnote", "append"):
            for behind in (1, 5):
                k = f"S6{kind}{behind}"
                if c.get(f"{k}.new", {}).get("holds_all", 0) != 1:
                    fails.append(f"seed {seed}: H2/S6 {k}.new {c.get(f'{k}.new')}")
                if c.get(f"{k}.today", {}).get("holds_all", 0):
                    fails.append(f"seed {seed}: S6 plant {k}.today not RED {c.get(f'{k}.today')}")
        if c.get("H3", {}).get("differ"):
            fails.append(f"seed {seed}: H3 {c['H3']}")
        for a in ("today", "new"):
            if c.get(f"S5.{a}", {}).get("WROTE"):
                fails.append(f"seed {seed}: H4 S5.{a} wrote {c[f'S5.{a}']}")
        for s in ("S3L", "S3U"):
            v = share(c.get(f"{s}.new", {}), "holds_all")
            if v is None or v < 0.95:
                fails.append(f"seed {seed}: H5 {s}.new holds-all {v}")
        for s in ("S1", "S2", "S3L"):
            v = share(c.get(f"{s}.today", {}), "holds_all")
            if v is not None and v >= 0.5:
                fails.append(f"seed {seed}: plant {s}.today not RED (holds-all {v})")
    if H7["pairs"]:
        agree = 1 - len(H7["diff"]) / H7["pairs"]
        if agree < 0.99:
            fails.append(f"H7 trimmed/untrimmed agree {agree:.4f} < 0.99")
    if WALKS:
        same = sum(1 for k1, full, _w in WALKS if k1 == full) / len(WALKS)
        if same < 0.99:
            fails.append(f"H8 K1 picks the full walk's base in {same:.4f} < 0.99 of syncs")
    return fails


def timing():
    """H6: the NEW arm on the full ledger bytes, a copy current and a copy behind by one landing."""
    def show(rev):
        return git(ROOT, "show", f"{rev}:{PATH}").replace("\r\n", "\n")
    rows = []
    global CHECK_H7
    CHECK_H7 = False
    P, A, B = "d5efdabe", "f1e56c93", "e44a4864"
    d = tempfile.mkdtemp(prefix="mc_cl737_t_")
    try:
        git(d, "init", "-q")
        git(d, "config", "user.email", "mc@local")
        git(d, "config", "user.name", "mc")
        cm = {}
        for rev in (P, A, B):
            with open(os.path.join(d, PATH), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(show(rev))
            git(d, "add", PATH)
            git(d, "commit", "-q", "-m", rev)
            cm[rev] = git(d, "rev-parse", "HEAD").strip()
        for name, copy_rev, base_rev, theirs_rev in (("current: A3's landing P->A", P, P, A),
                                                     ("behind by one: landing A->B", P, A, B)):
            set_copy(d, show(copy_rev))
            t = time.perf_counter()
            r = new_proto(d, PATH, show(base_rev), show(theirs_rev), cm[base_rev])
            rows.append({"case": name, "state": r.state, "seconds": round(time.perf_counter() - t, 1)})
            print(rows[-1], flush=True)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    # H6b: D1's walk on the REAL ledger history (parent d5efdabe, a current copy), K1 and the full K
    ours = show(P)
    diffs = walk_diffs(ROOT, PATH, P, K)
    eol_only = sum(1 for _s, a, r in diffs if a == r and a)
    for name, stop in (("K1 walk", STOP), ("full walk K=120", None)):
        t = time.perf_counter()
        sha, dist, walked = closest_base(ROOT, PATH, P, ours, ours, stop=stop)
        rows.append({"case": name, "base": sha[:9], "distance": dist, "walked": walked,
                     "seconds": round(time.perf_counter() - t, 1), "eol_only_commits_in_120": eol_only})
        print(rows[-1], flush=True)
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, action="append", default=[])
    ap.add_argument("--shipped", action="store_true")
    ap.add_argument("--timing", action="store_true")
    a = ap.parse_args(argv)
    if a.timing:
        rows = timing()
        bad = [r for r in rows if r["seconds"] > 10 and r["case"] != "full walk K=120"]
        bad += [r for r in rows if r["case"] == "K1 walk" and r["seconds"] > 5]
        print("H6:", "PASS" if not bad else f"FAIL {bad}")
        return 1 if bad else 0
    new_arm = new_shipped if a.shipped else new_proto
    seeds = list(SEEDS) + a.seed
    res = {s: run_seed(s, new_arm) for s in seeds}
    fails = verdict(res)
    v = "GREEN" if not fails else "RED"
    rec = {"gate": "mc_cl737", "arm": "shipped" if a.shipped else "prototype", "seeds": seeds,
           "anchor": ANCHOR, "W": W, "KEEP": KEEP, "K": K, "REDO": REDO,
           "h7": {"pairs": H7["pairs"], "differences": H7["diff"][:20]},
           "results": res, "fails": fails, "verdict": v, "R24": R24}
    for seed, r in res.items():
        print(seed, r["window"], "lost", r["lost_lines_new"], "markers", r["conflict_markers_new"])
        for k in sorted(r["counts"]):
            print("   ", k, r["counts"][k])
    print("H7 pairs", H7["pairs"], "differences", len(H7["diff"]))
    for f in fails:
        print("FAIL:", f)
    print("VERDICT:", v)
    from adaptive_apex.governance import gate_report
    gate_report.write_record(json.dumps(rec, indent=1, default=str) + "\n", ARTIFACT)
    return 0 if v == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
