r"""F48 / CL-148 measurement: replay every ledger commit against ITS OWN TREE.

Part 1 — for every ledger commit C: the addenda new in C (vs C^) and the
lines added inside existing blocks; every cited `.py` span; whether the file
is in C's tree; if not, the first later commit that adds it, how many commits
and minutes later, and whether a push separated them (the remote-tracking
reflog). Part 2 — whether each absent citation's addendum is named in the
commit's own message (MINE) or not (TRAVELLING), and, for every new addendum
whose cited files ARE in C's tree, whether any quote verifies only against a
LATER version of a cited file (the unstaged-modification shape).

Read-only. Writes `artifacts/measure_f48_cited_evidence_history.txt`.
Recorded in research/R-F48-cited-evidence-unstaged.md section 1.

    py -3.14 scripts/measure_f48_cited_evidence_history.py
"""

import subprocess, sys, json, collections, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from adaptive_apex.governance import citation_check as cc

def git(*a):
    return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True).stdout.decode("utf-8", "replace")

CODE = cc.CODE_ROOTS
log = [l.split("\x1f") for l in git("log", "--reverse", "--format=%H\x1f%ct\x1f%an\x1f%P", "--", "MILESTONE_LEDGER.md").splitlines()]
allc = [l.split("\x1f") for l in git("log", "--reverse", "--format=%H\x1f%ct", "HEAD").splitlines()]
order = {h: i for i, (h, _) in enumerate(allc)}
ctime = {h: int(t) for h, t in allc}
pushes = [l.split()[0] for l in git("reflog", "show", "--format=%H", "origin/m14/kc4-spa-and-library-backtesting").splitlines()]
push_idx = sorted(order[git("rev-parse", p).strip()] for p in pushes if git("rev-parse", p).strip() in order)

blob_cache = {}
def blocks_of(rev):
    b = git("rev-parse", f"{rev}:MILESTONE_LEDGER.md").strip()
    if not b or "fatal" in b:
        return []
    if b not in blob_cache:
        t = git("cat-file", "-p", b).replace("\r\n", "\n")
        blob_cache.clear() if len(blob_cache) > 4 else None
        blob_cache[b] = [(a.number, a.title, a.text) for a in cc.split_addenda(t)]
    return blob_cache[b]

def tree_of(c):
    return set(git("ls-tree", "-r", "--name-only", c).splitlines())

def resolve(tok, tree):
    if "/" not in tok:
        hits = [t for t in tree if t.rsplit("/", 1)[-1] == tok and t.split("/")[0] in CODE and "__pycache__" not in t]
        return ("IN", hits[0]) if len(hits) == 1 else (("AMBIG", None) if hits else ("ABSENT", None))
    for b in ("", "adaptive_apex/"):
        if b + tok in tree:
            return ("IN", b + tok)
    return ("ABSENT", None)

land_cache = {}
def first_landing(tok, after_idx):
    """first commit (in HEAD's history, after after_idx) whose diff ADDS a file the token names"""
    if tok not in land_cache:
        if "/" in tok:
            specs = [tok, "adaptive_apex/" + tok]
        else:
            specs = [f":(glob)**/{tok}"]
        hs = git("log", "--reverse", "--diff-filter=A", "--format=%H", "--", *specs).split()
        land_cache[tok] = [order[h] for h in hs if h in order]
    later = [i for i in land_cache[tok] if i > after_idx]
    return later[0] if later else None

rows = []
for k, (c, t, author, parents) in enumerate(log):
    par = parents.split()[0] if parents else None
    new_b = blocks_of(c)
    old_b = blocks_of(par) if par else []
    pool = collections.Counter((n, ti) for n, ti, _ in old_b)
    old_text = {}
    for n, ti, tx in old_b:
        old_text.setdefault((n, ti), []).append(tx)
    cited = []   # (kind, number, token)
    for n, ti, tx in new_b:
        if pool[(n, ti)] > 0:
            pool[(n, ti)] -= 1
            olds = old_text[(n, ti)]
            # text added inside an existing block: lines not in the old block
            o = collections.Counter(olds[0].split("\n"))
            added = "\n".join(l for l in tx.split("\n") if o[l] <= 0)
            if added.strip():
                for tok in dict.fromkeys(cc.CODE_PATH.findall(added)):
                    cited.append(("note", n, tok))
        else:
            for tok in dict.fromkeys(cc.CODE_PATH.findall(tx)):
                cited.append(("new", n, tok))
    if not cited:
        continue
    tree = tree_of(c)
    ptree = tree_of(par) if par else set()
    ci = order.get(c)
    for kind, n, tok in cited:
        st, rel = resolve(tok, tree)
        row = dict(commit=c[:7], idx=ci, author=author, kind=kind, addendum=n, token=tok, state=st)
        if st == "ABSENT":
            li = first_landing(tok, ci)
            if li is not None:
                row.update(landed_gap_commits=li - ci, landed_gap_min=round((ctime[allc[li][0]] - int(t)) / 60, 1),
                           landed_commit=allc[li][0][:7],
                           push_between=any(ci <= p < li for p in push_idx))
            else:
                row.update(landed=None)
        rows.append(row)
    if k % 50 == 0:
        print(k, len(log), len(rows), file=sys.stderr, flush=True)

PART1 = dict(ledger_commits=len(log), pushes=len(push_idx), rows=rows)


# ---- summary of part 1
import io, contextlib
_buf = io.StringIO()
with contextlib.redirect_stdout(_buf):
    import statistics as st
    d = PART1
    R = d["rows"]
    print("ledger commits", d["ledger_commits"], "pushes", d["pushes"], "cited spans", len(R))
    print(collections.Counter((r["kind"], r["state"]) for r in R))
    A = [r for r in R if r["state"] == "ABSENT"]
    L = [r for r in A if "landed_gap_commits" in r]
    N = [r for r in A if "landed_gap_commits" not in r]
    print("absent", len(A), "landed later", len(L), "never", len(N))
    print("distinct (add,tok) absent", len({(r["addendum"], r["token"]) for r in A}),
          "landed", len({(r["addendum"], r["token"]) for r in L}),
          "never", len({(r["addendum"], r["token"]) for r in N}))
    g = [r["landed_gap_commits"] for r in L]
    m = [r["landed_gap_min"] for r in L]
    print("gap commits: median", st.median(g), "max", max(g), sorted(collections.Counter(min(x, 10) for x in g).items()))
    ms = sorted(m)
    print("gap minutes: median", st.median(m), "p75", ms[int(.75 * len(ms))], "p90", ms[int(.9 * len(ms))], "max", max(m))
    print("push between", sum(r["push_between"] for r in L))
    print("same-author landing unknown; commits with any absent", len({r["commit"] for r in A}),
          "of commits with citations", len({r["commit"] for r in R}))
    print("absent by kind", collections.Counter(r["kind"] for r in A))
    # per-year-ish: commit idx buckets
    print("absent landed by commit idx bucket", sorted(collections.Counter(r["idx"] // 500 for r in L).items()))
    for r in N:
        print("NEVER", r["commit"], r["kind"], r["addendum"], r["token"])
    print("--- landed rows, largest gaps")
    for r in sorted(L, key=lambda r: -r["landed_gap_min"])[:15]:
        print(r["commit"], r["kind"], r["addendum"], r["token"], r["landed_gap_commits"], r["landed_gap_min"])

# ---- part 2
with contextlib.redirect_stdout(_buf):

    import re
    rows = PART1["rows"]
    msg_cache = {}
    def msg(c):
        if c not in msg_cache:
            msg_cache[c] = git("log", "-1", "--format=%B", c)
        return msg_cache[c]

    def named(n, text):
        return re.search(rf"(?:addend(?:um|a)[^\n]{{0,40}}?\b{n}\b|\b{n}\b[^\n]{{0,12}}addend)", text, re.I) is not None

    out_a = collections.Counter()
    detail = []
    for r in rows:
        if r["state"] != "ABSENT":
            continue
        m = msg(r["commit"])
        who = "MINE" if named(r["addendum"], m) else "TRAVELLING"
        landed1 = r.get("landed_gap_commits") == 1
        out_a[(who, "landed" if "landed_gap_commits" in r else "never")] += 1
        detail.append((r["commit"], r["addendum"], r["token"], who, r.get("landed_gap_commits")))
    print("ABSENT by mine/travelling x landed:", dict(out_a))
    c_by = collections.defaultdict(set)
    for c, n, t, w, g in detail:
        c_by[(c, w)].add(n)
    print("commits with absent MINE:", len({c for (c, w) in c_by if w == "MINE"}),
          "with absent TRAVELLING:", len({c for (c, w) in c_by if w == "TRAVELLING"}))

    # (b) quote verification at the commit's own tree vs later
    log = [l.split("\x1f") for l in git("log", "--reverse", "--format=%H\x1f%P", "--", "MILESTONE_LEDGER.md").splitlines()]
    allc = git("log", "--reverse", "--format=%H", "HEAD").split()
    order = {h: i for i, h in enumerate(allc)}
    blob = {}
    def show(rev, path):
        k = (rev, path)
        if k not in blob:
            blob[k] = " ".join(git("show", f"{rev}:{path}").split())
        return blob[k]
    def next_change(c, path):
        hs = git("log", "--reverse", "--format=%H", f"{c}..HEAD", "--", path).split()
        hs = [h for h in hs if order.get(h, 10**9) - order.get(c, 0) <= 5]
        return hs[0] if hs else None

    stats = collections.Counter()
    examples = []
    prev_adds = None
    for k, (c, parents) in enumerate(log):
        par = parents.split()[0] if parents else None
        new_t = git("show", f"{c}:MILESTONE_LEDGER.md").replace("\r\n", "\n")
        adds = cc.split_addenda(new_t)
        if par:
            old_t = git("show", f"{par}:MILESTONE_LEDGER.md").replace("\r\n", "\n")
            pool = collections.Counter((a.number, a.title) for a in cc.split_addenda(old_t))
        else:
            pool = collections.Counter()
        tree = None
        for a in adds:
            key = (a.number, a.title)
            if pool[key] > 0:
                pool[key] -= 1
                continue
            toks = list(dict.fromkeys(cc.CODE_PATH.findall(a.text)))
            quotes = cc._quotes(a.text)
            if not toks or not quotes:
                continue
            if tree is None:
                tree = set(git("ls-tree", "-r", "--name-only", c).splitlines())
            rels = []
            for t in toks:
                for b in ("", "adaptive_apex/"):
                    if b + t in tree:
                        rels.append(b + t); break
                else:
                    if "/" not in t:
                        hits = [p for p in tree if p.rsplit("/", 1)[-1] == t and p.split("/")[0] in cc.CODE_ROOTS]
                        if len(hits) == 1:
                            rels.append(hits[0])
            if not rels:
                continue
            hit_now = {q for q in quotes for r in rels if q in show(c, r)}
            later_only = set()
            for r in rels:
                nc = next_change(c, r)
                if not nc:
                    continue
                body = show(nc, r)
                later_only |= {q for q in quotes if q not in hit_now and q in body}
            stats["addenda_checked"] += 1
            stats["verified_at_own_tree"] += bool(hit_now)
            if later_only:
                stats["addenda_with_quote_only_in_later_version"] += 1
                stats["verdict_flips_UNVERIFIED_to_VERIFIED"] += (not hit_now)
                examples.append((c[:7], a.number, len(later_only), bool(hit_now), sorted(later_only)[0][:90]))
        if k % 100 == 0:
            print(k, file=sys.stderr, flush=True)
    print(dict(stats))
    for e in examples[:40]:
        print(e)

_txt = _buf.getvalue()
(ROOT / "artifacts" / "measure_f48_cited_evidence_history.txt").write_text(_txt, encoding="utf-8")
print(_txt)
