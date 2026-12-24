"""F345 / CL-1634: replay a real vault landing through the revert guard, old (per-hunk, HEAD dd7a38ef8)
and new (one blame per file), timing each and comparing what each reads. Read-only on the vault: git
show and git blame only.

    py -3.14 research/cl1634/replay_landing.py <vault commit> old|new
"""
import importlib.util, pathlib, sys, time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from adaptive_apex.governance import commit_guard as NEW

VAULT = str(pathlib.Path.home() / "Documents" / "AMOS-vault")
PATH = "05-build/open-items.md"


def old_module():
    # kept as .py.txt (`git show dd7a38ef8:adaptive_apex/governance/commit_guard.py`) so no census
    # reads the frozen copy as estate code
    p = pathlib.Path(__file__).with_name("_cg_head_dd7a38ef8.py.txt")
    import importlib.machinery
    spec = importlib.util.spec_from_loader("cg_old", importlib.machinery.SourceFileLoader("cg_old", str(p)))
    m = importlib.util.module_from_spec(spec)
    sys.modules["cg_old"] = m
    spec.loader.exec_module(m)
    return m


commit, which = sys.argv[1], sys.argv[2]
CG = old_module() if which == "old" else NEW
parent = CG._git(VAULT, "rev-parse", commit + "^").stdout.decode().strip()
head_txt, new_txt = CG.show(VAULT, parent, PATH), CG.show(VAULT, commit, PATH)
calls = []
real = CG._git
CG._git = lambda repo, *a, **k: (calls.append(a[0]) if a and a[0] == "blame" else None) or real(repo, *a, **k)
t = time.time()
# S1 needs a working-copy mtime; a blob landing has none (safe_commit passes mtime only for a worktree
# source), so the replay passes None exactly as the 99-cell blob landing did
hits, trunc = CG.revert_evidence(VAULT, parent, PATH, head_txt, new_txt, mtime=None)
dt = time.time() - t
print(f"{which}: commit {commit[:9]} parent {parent[:9]} blame calls {calls.count('blame')} "
      f"seconds {dt:.1f} truncated {trunc} hits {[(h.commit[:9], h.signature) for h in hits]}")
