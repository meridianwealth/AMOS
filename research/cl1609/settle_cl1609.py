"""F345 (session A13, 2026-12-24): mark CL-1609 DONE with its evidence. Vault working copy and HEAD under the
door's lock; writes the HEAD-plus-mine blob. Pattern of research/cl1575/settle_cl1575.py. Usage: settle_cl1609.py BLOB_OUT"""
import subprocess, sys
sys.path.insert(0, ".")
from adaptive_apex.governance import fault_intake as FI, git_env as GE
from adaptive_apex.governance.vault_path import vault_root
from adaptive_apex.runtime.durable_replace import write_bytes
from pathlib import Path
V = vault_root(); REL = "05-build/open-items.md"; P = V / REL
DONE = "~~OPEN~~ DONE 2026-12-24 (session A13, F345 / CL-1609, commit 00174aed, ledger addendum 2046): tools/assignments.py report takes --corrects DIGEST, passing CL-1438's by-name correction to record_handoff (refused, nothing written, unless it names a standing record of that cluster and session); every recorded report prints its own name; new verb handoffs CLUSTER [--session S] lists each report STANDING or CORRECTED by the close's own reading (uncorrected_handoffs). Live 2026-12-24 (evidence@7a3d4e226d52): 2 corrections in 881 records, both F320 by library call, listed CORRECTED. Proof tests/test_cl1609_report_corrects_flag.py 5/5 (3 plants failed on d7a85e57); focused 317/317; fix_blast 0 moved. Note research/R-CL1609-report-corrects-flag.md. Residual: none"


def edit(text):
    L = text.split("\n")
    h = [i for i, l in enumerate(L) if l.startswith("| **CL-1609** |")]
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
