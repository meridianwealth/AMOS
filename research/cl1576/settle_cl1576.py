"""F345 (session A13, 2026-12-24): mark CL-1576 DONE with its evidence. Vault working copy and HEAD under the
door's lock; writes the HEAD-plus-mine blob. Pattern of research/cl1575/settle_cl1575.py. Usage: settle_cl1576.py BLOB_OUT"""
import subprocess, sys
sys.path.insert(0, ".")
from adaptive_apex.governance import fault_intake as FI, git_env as GE
from adaptive_apex.governance.vault_path import vault_root
from adaptive_apex.runtime.durable_replace import write_bytes
from pathlib import Path
V = vault_root(); REL = "05-build/open-items.md"; P = V / REL
DONE = ("~~OPEN~~ DONE 2026-12-24 (session A13, F345 / CL-1576, commit b1b6c34b, ledger addendum 2036): the "
        "close's check R reads governance/ruled_acts over the hand's rows (the board's and the hand's) and refuses "
        "while a recorded ruling's act is UNAPPLIED or MISSING, naming the act; an unreadable census is said, never "
        "read as none owed (handoff_check.check_ruled_acts). Live 2026-12-24: 0 of 9 declared switches owe, so no "
        "queued close is refused today. Proof tests/test_cl1576_close_reads_ruled_acts.py 5/5 (4 plants failed on "
        "176680d6); focused 848/848; fix_blast 0 moved. Note research/R-CL1576-close-reads-ruled-acts.md. "
        "Residual: none")


def edit(text):
    L = text.split("\n")
    h = [i for i, l in enumerate(L) if l.startswith("| **CL-1576** |")]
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
