"""CL-1580's settled cell gains `Residual: none.` (CL-1223 grammar) in the vault working copy and the
HEAD-plus-mine blob, under the door's lock. Usage: settle_cl1580_residual.py BLOB"""
import sys
sys.path.insert(0, ".")
from pathlib import Path
from adaptive_apex.governance import fault_intake as FI
from adaptive_apex.governance.vault_path import vault_root
from adaptive_apex.runtime.durable_replace import write_bytes
P = vault_root() / "05-build/open-items.md"; B = Path(sys.argv[1])
TAIL = "Note research/R-CL1580-pipeline-threads-gate-clock.md |"
def edit(t):
    L = t.split("\n"); h = [i for i, l in enumerate(L) if l.startswith("| **CL-1580** |")]
    assert len(h) == 1 and L[h[0]].rstrip().endswith(TAIL), h
    L[h[0]] = L[h[0]].rstrip()[: -1] + "Residual: none. |"
    return "\n".join(L)
with FI.door_lock(FI.DOOR_LOCK):
    for f in (P, B):
        write_bytes(f, edit(f.read_bytes().decode("utf-8")).encode("utf-8"))
print("ok")
