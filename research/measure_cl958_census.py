"""CL-958 (F74, session A6): the standing promotion reds, census and owners. READ-ONLY.

Reads, from the live tree (argv[1], default the prod tree):
  data/governance/promotion_acts.jsonl   seq 15..last: new_failures, record.carried, record.mc.accepted
  data/governance/gate_verdicts.jsonl    rows on >= 2026-11-21: verdicts per gate, per commit
  config/promotion_carried.json          the carried set
and, from this worktree: the vault register (id_registry.build_index, the live working copy)
and release_gates.GATE_BUDGETS_S.

Prints JSON: the stable census (red in ALL of seq 15, 16, 17), the stable-through-last set,
the flicker set, each node's owner reading, the timeout table, and K2 (gates on the 900 s
default with a TIMEOUT and no GREEN since 2026-11-21).

Run: PYTHONIOENCODING=utf-8 py -3.14 research/measure_cl958_census.py [LIVE_TREE] > out.json
"""
import collections
import json
import os
import re
import sys

LIVE = sys.argv[1] if len(sys.argv) > 1 else r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod"
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

from adaptive_apex.governance.id_registry import build_index  # noqa: E402
from adaptive_apex.governance.release_gates import GATE_BUDGETS_S  # noqa: E402
from tools.fold_clusters import status_reads_open  # noqa: E402

SINCE = "2026-11-21"
CENSUS_SEQS = (15, 16, 17)


def jl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


acts = [r for r in jl(os.path.join(LIVE, "data/governance/promotion_acts.jsonl")) if r["seq"] >= 15]
by_seq = {r["seq"]: r for r in acts}
fails = {s: set(r["event"]["new_failures"]) for s, r in by_seq.items()}
seqs = sorted(fails)
stable = set.intersection(*(fails[s] for s in CENSUS_SEQS))
stable_all = set.intersection(*(fails[s] for s in seqs))
union = set.union(*(fails[s] for s in CENSUS_SEQS))
flicker = union - stable

last = by_seq[seqs[-1]]["event"]["record"]
carried = {c["node"]: c["fault"] for c in last.get("carried", [])}
accepted = {"gate:" + a["gate"]: a.get("ruling") for a in last.get("mc", {}).get("accepted", [])}

# verdicts per gate since SINCE, all sources, and per (gate, commit) for the promotion's own runs
verd = collections.defaultdict(collections.Counter)
secs = collections.defaultdict(list)
prom = collections.defaultdict(collections.Counter)
for r in jl(os.path.join(LIVE, "data/governance/gate_verdicts.jsonl")):
    if r["on"] < SINCE:
        continue
    verd[r["gate"]][r["verdict"]] += 1
    if r["verdict"] == "TIMEOUT":
        secs[r["gate"]].append(r["seconds"] or 0)
    if r["source"] == "release_gate":
        prom[(r["gate"], r["commit"])][r["verdict"]] += 1

ix = build_index()
rows = [i for i in ix.issuances if i.prefix == "CL"]


def stem(node):
    p = node.split("::")[0]
    p = p[5:] if p.startswith("gate:") else p
    return os.path.splitext(os.path.basename(p))[0]


def naming_rows(node):
    s = stem(node)
    pat = re.compile(r"(?<![A-Za-z0-9_])" + re.escape(s) + r"(?![A-Za-z0-9_])")
    out = []
    for i in rows:
        if pat.search(" | ".join(i.cells) if i.cells else (i.text or "")):
            out.append((i.local, "OPEN" if status_reads_open(i) else "closed"))
    return sorted(set(out))


def docstring_ids(node):
    p = node.split("::")[0]
    p = p[5:] if p.startswith("gate:") else p
    fp = os.path.join(LIVE, p)
    if not os.path.exists(fp):
        return None
    head = open(fp, encoding="utf-8", errors="replace").read(4000)
    ids = sorted(set(re.findall(r"CL-\d+", head)), key=lambda x: int(x[3:]))
    return [(c, row_status(c)) for c in ids]


def row_status(cl):
    hit = [i for i in rows if i.local == cl[3:]]
    if not hit:
        return "unregistered"
    return "OPEN" if any(status_reads_open(i) for i in hit) else "closed"


def owner(node):
    named = naming_rows(node)
    open_named = [r for r, st in named if st == "OPEN"]
    if node in carried:
        return "CARRIED " + carried[node], named
    if node in accepted:
        return "ACCEPTED " + str(accepted[node]), named
    if open_named:
        return "OPEN ROW " + ",".join("CL-" + r for r in open_named), named
    return "NONE", named


def seq_verdict(node, s):
    if not node.startswith("gate:"):
        return "test"
    c = prom.get((node[5:], by_seq[s]["event"]["commit"]))
    return dict(c) if c else None


out = {"seqs": seqs, "census_seqs": CENSUS_SEQS,
       "counts": {"stable": len(stable), "stable_all": len(stable_all), "flicker": len(flicker),
                  **{f"seq{s}": len(fails[s]) for s in seqs}},
       "stable": [], "flicker": [], "k2": [], "budget_timeouts": []}
for n in sorted(stable):
    o, named = owner(n)
    g = n[5:] if n.startswith("gate:") else None
    out["stable"].append({"node": n, "owner": o, "named_by": named, "docstring_ids": docstring_ids(n),
                          "red_through_last": n in stable_all,
                          "in_seqs_after": [s for s in seqs if s > 17 and n in fails[s]],
                          "verdicts_since": dict(verd.get(g, {})) if g else None,
                          "budget": GATE_BUDGETS_S.get(g) if g else None})
for n in sorted(flicker):
    o, _ = owner(n)
    out["flicker"].append({"node": n, "in": [s for s in CENSUS_SEQS if n in fails[s]], "owner": o})
for g, c in sorted(verd.items()):
    if c.get("TIMEOUT") and not c.get("GREEN"):
        row = {"gate": g, "verdicts": dict(c), "timeout_h": round(sum(secs[g]) / 3600, 1),
               "median_timeout_s": sorted(secs[g])[len(secs[g]) // 2], "budget": GATE_BUDGETS_S.get(g)}
        o, named = owner("gate:" + g)
        row["owner"], row["named_by"], row["docstring_ids"] = o, named, docstring_ids("gate:" + g)
        (out["k2"] if g not in GATE_BUDGETS_S else out["budget_timeouts"]).append(row)
print(json.dumps(out, indent=1))
