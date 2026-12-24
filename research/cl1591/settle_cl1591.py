"""F345 (session A13, 2026-12-24): mark CL-1591 DONE with its evidence. Vault working copy and HEAD under the
door's lock; writes the HEAD-plus-mine blob. Pattern of research/cl1575/settle_cl1575.py. Usage: settle_cl1591.py BLOB_OUT"""
import subprocess, sys
sys.path.insert(0, ".")
from adaptive_apex.governance import fault_intake as FI, git_env as GE
from adaptive_apex.governance.vault_path import vault_root
from adaptive_apex.runtime.durable_replace import write_bytes
from pathlib import Path
V = vault_root(); REL = "05-build/open-items.md"; P = V / REL
DONE = "~~OPEN~~ DONE 2026-12-24 (session A13, F345 / CL-1591, commit fd2d07eb, ledger addendum 2060): scripts/mc_f168_falling_rule.py declares R24 as the dict the R-24 census reads (red: F3 on flat noise; green: R1d on the same noise, pre-registered clause 1; seeds fixed 7, 11, 683 and fresh; pre-registration 57fb886e), and tests/test_cl1591_mc_f168_r24_dict.py binds it to the gate's SEEDS and RULES; no rule, seed or verdict moves, the gate is not re-run. Census other tracks 546 -> 547 of 848. Proof 3/3 (2 plants failed on 00174aed); census tests 83/83; fix_blast 0 moved. Note research/R-CL1591-mc-f168-r24-dict.md. Residual: none"


def edit(text):
    L = text.split("\n")
    h = [i for i, l in enumerate(L) if l.startswith("| **CL-1591** |")]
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
