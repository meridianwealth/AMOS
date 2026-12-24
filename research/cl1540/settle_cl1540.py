"""F345 (session A13, 2026-12-24): record CL-1540 O4 PARTLY BUILT, the row kept OPEN. Vault working copy and HEAD under the
door's lock; writes the HEAD-plus-mine blob. Pattern of research/cl1575/settle_cl1575.py. Usage: settle_cl1540.py BLOB_OUT"""
import subprocess, sys
sys.path.insert(0, ".")
from adaptive_apex.governance import fault_intake as FI, git_env as GE
from adaptive_apex.governance.vault_path import vault_root
from adaptive_apex.runtime.durable_replace import write_bytes
from pathlib import Path
V = vault_root(); REL = "05-build/open-items.md"; P = V / REL
DONE = "OPEN — PARTLY BUILT 2026-12-24 (session A13, F345 / CL-1540 O4, commit 8600ad76, ledger addendum 2061, the act R-CL1540 rules, addendum 2047): every red-cause probe a close runs prints one line of its phases (absence check, worktree, vault copy, pytest and the node's own seconds inside it, vault release, worktree removal, total) on the close's edge clock; tools/close_phases.py --probes reads them. No bound set, no verdict moved. One live probe: worktree 49.0 s of 83.2 s. Proof 16/16 (13 plants failed on f43cee9f); focused 968/968; fix_blast OWED (host memory stop). Note research/R-CL1540-O4-probe-phase-timing.md. STILL OPEN: read the week (on or after 2026-12-31) and report where the hour goes; any per-probe bound returns to Hussain as a numbered proposal, a timed-out probe never RED"


def edit(text):
    L = text.split("\n")
    h = [i for i, l in enumerate(L) if l.startswith("| **CL-1540** |")]
    assert len(h) == 1 and L[h[0]].rstrip().endswith("| OPEN |"), h
    L[h[0]] = L[h[0]].rstrip()[: -len("| OPEN |")] + f"| {DONE} |"
    return "\n".join(L)


with FI.door_lock(FI.DOOR_LOCK):
    st = P.stat().st_mtime_ns; wc = P.read_bytes().decode("utf-8")
    head = subprocess.run(["git", "-C", str(V), "rev-parse", "HEAD"], capture_output=True, text=True,
                          env=GE.scrubbed()).stdout.strip()
    ht = subprocess.run(["git", "-C", str(V), "show", f"{head}:{REL}"], capture_output=True,
                        env=GE.scrubbed()).stdout.decode("utf-8")
    wa, ha = edit(wc), edit(ht)
    if P.stat().st_mtime_ns != st: raise SystemExit("working copy moved under the lock")
    write_bytes(Path(sys.argv[1]), ha.encode("utf-8")); write_bytes(P, wa.encode("utf-8"))
print(head)
