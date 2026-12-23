"""F345 / CL-1459 batch 16 (session A13): apply the CL-1247 strike and the batch-16 declarations to the vault
working copy and to HEAD under the door's lock; write the HEAD-plus-mine blob. Usage: land16.py BLOB_OUT"""
import subprocess, sys
sys.path.insert(0, "."); sys.path.insert(0, "tools")
import residual_backlog as RB
from adaptive_apex.governance import fault_intake as FI, git_env as GE
from adaptive_apex.governance.vault_path import vault_root
from adaptive_apex.runtime.durable_replace import write_bytes
from pathlib import Path
V = vault_root(); REL = "05-build/open-items.md"; P = V / REL
OLD = "Residual: a halved weekly cadence"
NEW = ("~~Residual:~~ *(word struck 2026-12-23, A13, F345: an off-grammar Residual word the guard's reader cannot "
       "parse; the text after it is unchanged)* a halved weekly cadence")
def strike(t):
    L = t.split("\n"); h = [i for i, l in enumerate(L) if l.startswith("| **CL-1247** |")]
    assert len(h) == 1 and L[h[0]].count(OLD) == 1
    L[h[0]] = L[h[0]].replace(OLD, NEW); return "\n".join(L)
decls = RB.read_batch("research/data/R-CL1459/batch16_last.tsv")
with FI.door_lock(FI.DOOR_LOCK):
    st = P.stat().st_mtime_ns
    wc = P.read_bytes().decode("utf-8")
    head = subprocess.run(["git", "-C", str(V), "rev-parse", "HEAD"], capture_output=True, text=True, env=GE.scrubbed()).stdout.strip()
    ht = subprocess.run(["git", "-C", str(V), "show", f"{head}:{REL}"], capture_output=True, env=GE.scrubbed()).stdout.decode("utf-8")
    wa = RB.declare_text(strike(wc), decls, on="2026-12-23", by="A13")
    ha = RB.declare_text(strike(ht), decls, on="2026-12-23", by="A13")
    if P.stat().st_mtime_ns != st: raise SystemExit("working copy moved under the lock")
    write_bytes(Path(sys.argv[1]), ha.encode("utf-8")); write_bytes(P, wa.encode("utf-8"))
print(head)
