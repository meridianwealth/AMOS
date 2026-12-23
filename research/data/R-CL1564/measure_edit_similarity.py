"""CL-1564 step 10: does difflib's ratio separate an IN-PLACE EDIT of a line
from an UNRELATED line, on our own stores? EDIT pairs: every 1:1 replace hunk
(one line out, one line in) in the last N commits of a path. UNRELATED pairs:
adjacent distinct non-blank lines of the path at HEAD (neighbouring register
rows; neighbouring ledger paragraphs). Prints quantiles and the count on the
wrong side of 0.6 (difflib.get_close_matches' default cutoff). Read-only."""
import difflib, subprocess, sys, statistics
def git(repo, *a):
    return subprocess.run(["git", *a], cwd=repo, capture_output=True).stdout.decode("utf-8", "replace")
def edit_pairs(repo, path, n):
    out, pairs, minus, plus = git(repo, "log", "-p", "-U0", "--no-color", f"-{n}", "--format=tformat:@@C", "--", path), [], [], []
    def flush():
        if len(minus) == 1 and len(plus) == 1 and minus[0].strip() and plus[0].strip():
            pairs.append((minus[0], plus[0]))
    for ln in out.split("\n"):
        ln = ln.rstrip("\r")
        if ln.startswith("@@"):
            flush(); minus.clear(); plus.clear()
        elif ln.startswith("-") and not ln.startswith("---"):
            minus.append(ln[1:])
        elif ln.startswith("+") and not ln.startswith("+++"):
            plus.append(ln[1:])
    flush()
    return pairs
def unrelated(repo, path, n):
    t = [l for l in git(repo, "show", f"HEAD:{path}").replace("\r\n", "\n").split("\n") if l.strip()]
    t = t[-n:]
    return [(a, b) for a, b in zip(t, t[1:]) if a != b]
def q(xs):
    xs = sorted(xs); k = len(xs)
    return {p: round(xs[min(k - 1, int(p * k))], 3) for p in (0.0, 0.01, 0.05, 0.5, 0.95, 0.99)} | {"max": round(xs[-1], 3), "n": k}
TH = 0.6
for repo, path, n in ((sys.argv[1], "05-build/open-items.md", 400), (sys.argv[2], "MILESTONE_LEDGER.md", 400)):
    e = [difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() for a, b in edit_pairs(repo, path, n)]
    u = [difflib.SequenceMatcher(None, a, b, autojunk=False).ratio() for a, b in unrelated(repo, path, 600)]
    print(path)
    print("  EDIT 1:1 replace pairs:", q(e) if e else "none", " below", TH, ":", sum(x < TH for x in e))
    print("  UNRELATED adjacent    :", q(u), " at/above", TH, ":", sum(x >= TH for x in u))
