"""CL-1680 own measurement (read-only): the live claims ledger's units under HEAD's and the fixed norm_path.

py -3.14 research/cl1680/measure_cl1680.py <live root>
"""
import collections, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from adaptive_apex.governance import fold_claims as FC

live = Path(sys.argv[1])
ledger = live / FC.LEDGER_REL
units, rows = collections.Counter(), 0
for line in ledger.read_text(encoding="utf-8", errors="replace").splitlines():
    line = line.strip().strip("\x00")
    if not line:
        continue
    try:
        r = json.loads(line)
    except ValueError:
        continue
    rows += 1
    for k in ("units", "want"):
        for u in r.get(k) or []:
            units[u.split(FC.SEP, 1)[0]] += 1

def head_norm(p):
    p = p.replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    return p

changed = {p: FC.norm_path(p) for p in units if FC.norm_path(p) != head_norm(p)}
still_abs = sorted(p for p in units if FC._is_absolute(FC.norm_path(p)))
st = FC.fold(FC.load(str(ledger)))
held_vault = sorted((s, c, u) for (s, c), h in st.active.items() for u in h.units
                    if u.split(FC.SEP, 1)[0].startswith(("0", "vault:")) or FC._is_absolute(u))
out = {"rows": rows, "distinct_paths": len(units),
       "paths_whose_key_changes": {p: [q, units[p]] for p, q in sorted(changed.items())},
       "repo_relative_paths_changed": sorted(p for p in changed if not (p.startswith("vault:") or FC._is_absolute(head_norm(p)))),
       "absolute_after_fix": {p: units[p] for p in still_abs},
       "active_vault_holdings_now": held_vault}
print(json.dumps(out, indent=1))
