"""F183 / CL-729 measurements: what the attention index ranks on, and whether a
presence HIT carries information about a judged PASS inside a class.

M5  per patch: attempts, hit yield, judged passes, passes per attempt; the
    WITHIN-class rank correlation of hit yield against passes per attempt
    (attempt-weighted, patches with >= 100 attempts), and the method-of-moments
    between-patch variance of the pass rate within a class beyond binomial
    noise (is there a patch signal at rung 2 at all?).
M6  does the PASS rate fall as a patch is mined? Every patch's attempts are
    split at its own attempt-median by file order; passes in the first half
    against the second, pooled (P-R24's reading at rung 2).
M7  the latest tick's INDEX_VALUE rows: the rank correlation of the index with
    each of its terms (shrunk yield, depletion, exploration bonus), read from
    the rows' own ev_basis strings.

Read-only; prints JSON. argv: bg_progress.jsonl, universe snapshot json,
fabric_ledger.jsonl.
"""
import json
import re
import sys
from collections import defaultdict

BG, UNI, FAB = sys.argv[1:4]
nodes = json.load(open(UNI, encoding="utf-8"))["nodes"]
r2p = {str((n.get("catalogue") or {}).get("research_symbol") or n["instrument"]):
       f'{n["asset_class"]}/{n["market"]}/{n["segment"]}' for n in nodes}

seq = defaultdict(list)          # patch -> [(hit, passed)] in file order
with open(BG, encoding="utf-8", errors="replace") as f:
    for line in f:
        if '"outcome"' not in line:
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        o, cell = r.get("outcome") or "", r.get("cell") or ""
        p = r2p.get(cell.split("|")[0])
        if p is None:
            continue
        if o.startswith("screen: absent"):
            seq[p].append((0, 0))
        elif o.startswith("pilot:") or o.startswith("judged:"):
            seq[p].append((1, int(o.startswith("judged: PASSED"))))


def rank(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2.0
        i = j + 1
    return r


def spearman(x, y):
    if len(x) < 3:
        return None
    rx, ry = rank(x), rank(y)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    sxy = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    sx = sum((a - mx) ** 2 for a in rx) ** 0.5
    sy = sum((b - my) ** 2 for b in ry) ** 0.5
    return round(sxy / (sx * sy), 3) if sx and sy else None


patches = {}
for p, s in seq.items():
    n = len(s)
    h = sum(a for a, _ in s)
    k = sum(b for _, b in s)
    half = n // 2
    patches[p] = dict(attempts=n, hit_yield=round(h / n, 4), passes=k,
                      pass_rate=round(k / n, 5),
                      passes_first_half=sum(b for _, b in s[:half]),
                      passes_second_half=sum(b for _, b in s[half:]))

by_class = defaultdict(list)
for p, d in patches.items():
    by_class[p.split("/")[0]].append((p, d))
m5 = {}
for c, rows in sorted(by_class.items()):
    big = [d for _, d in rows if d["attempts"] >= 100]
    n_tot = sum(d["attempts"] for _, d in rows)
    k_tot = sum(d["passes"] for _, d in rows)
    m = k_tot / n_tot if n_tot else 0.0
    # method of moments: observed between-patch variance of the rate minus
    # the mean binomial variance m(1-m)/n_p, attempt-weighted
    if big and m > 0:
        w = [d["attempts"] for d in big]
        obs = sum(wi * (d["pass_rate"] - m) ** 2 for wi, d in zip(w, big)) / sum(w)
        noise = sum(wi * m * (1 - m) / d["attempts"] for wi, d in zip(w, big)) / sum(w)
        tau2 = obs - noise
    else:
        obs = noise = tau2 = None
    m5[c] = dict(patches=len(rows), patches_ge_100=len(big), attempts=n_tot,
                 passes=k_tot, pooled_pass_rate=round(m, 5),
                 within_class_spearman_hit_vs_pass=spearman(
                     [d["hit_yield"] for d in big], [d["pass_rate"] for d in big]),
                 between_patch_var_observed=None if obs is None else float(f"{obs:.3g}"),
                 binomial_noise_var=None if noise is None else float(f"{noise:.3g}"),
                 tau2_beyond_noise=None if tau2 is None else float(f"{tau2:.3g}"))
allbig = [d for d in patches.values() if d["attempts"] >= 100]
m5["_all_classes"] = dict(spearman_hit_vs_pass=spearman(
    [d["hit_yield"] for d in allbig], [d["pass_rate"] for d in allbig]),
    patches_ge_100=len(allbig))

m6 = dict(passes_first_half=sum(d["passes_first_half"] for d in patches.values()),
          passes_second_half=sum(d["passes_second_half"] for d in patches.values()))

# M7: the latest tick's INDEX_VALUE rows
last, rows = None, []
pat = re.compile(r"shrunk yield ([0-9.]+).*?depletion ([0-9.]+).*?exploration ([0-9.]+)")
with open(FAB, encoding="utf-8", errors="replace") as f:
    for line in f:
        if '"INDEX_VALUE"' not in line:
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("event") != "INDEX_VALUE":
            continue
        t = r.get("occurred_at")
        if t != last:
            last, rows = t, []
        mm = pat.search(r.get("ev_basis") or "")
        if mm:
            rows.append((r["patch_id"], float(r.get("expected_value") or 0.0),
                         float(mm.group(1)), float(mm.group(2)), float(mm.group(3))))
idx = [r[1] for r in rows]
m7 = dict(tick=last, patches=len(rows),
          spearman_index_vs_shrunk_yield=spearman(idx, [r[2] for r in rows]),
          spearman_index_vs_depletion=spearman(idx, [r[3] for r in rows]),
          spearman_index_vs_bonus=spearman(idx, [r[4] for r in rows]),
          spearman_index_vs_patch_pass_rate=spearman(
              [r[1] for r in rows if r[0] in patches],
              [patches[r[0]]["pass_rate"] for r in rows if r[0] in patches]),
          top8=[dict(patch=r[0], index=round(r[1], 4), yield_=r[2], depletion=r[3],
                     bonus=r[4], pass_rate=patches.get(r[0], {}).get("pass_rate"),
                     passes=patches.get(r[0], {}).get("passes"))
                for r in sorted(rows, key=lambda q: -q[1])[:8]])
print(json.dumps({"M5": m5, "M6": m6, "M7": m7,
                  "patches": {p: patches[p] for p in sorted(patches)
                              if patches[p]["attempts"] >= 100}}, indent=1))
