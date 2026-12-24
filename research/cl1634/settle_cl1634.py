"""F345 / CL-1634 (session A13, 2026-12-24): mark CL-1634 DONE with its evidence (FIX_DRILL step 22), in
the vault working copy and in HEAD under the door's lock; writes the HEAD-plus-mine blob. Pattern of
research/data/R-CL1459/settle_slices.py. Usage: settle_cl1634.py BLOB_OUT"""
import subprocess, sys
sys.path.insert(0, ".")
from adaptive_apex.governance import fault_intake as FI, git_env as GE
from adaptive_apex.governance.vault_path import vault_root
from adaptive_apex.runtime.durable_replace import write_bytes
from pathlib import Path
V = vault_root(); REL = "05-build/open-items.md"; P = V / REL
NEW = ("~~OPEN~~ DONE 2026-12-24 (session A13, F345 / CL-1634, commit ad3cf636, ledger addendum 2015): "
       "commit_guard.revert_evidence blames a file once per landing (_blame_ranges, every hunk's -L in one git "
       "blame) and MAX_HUNKS is retired, so no hunk goes unread; the 99-cell landing 41616521 replays in 55.1 s "
       "with 1 blame, against 1,701.0 s, 60 blames and truncated on dd7a38ef8; proof "
       "tests/test_cl1634_one_blame_per_file.py 4/4 (4 failed on dd7a38ef8), note "
       "research/R-CL1634-one-blame-per-file.md. Residual: none")


def settle(text):
    L = text.split("\n")
    h = [i for i, l in enumerate(L) if l.startswith("| **CL-1634** |")]
    assert len(h) == 1 and L[h[0]].rstrip().endswith("| OPEN |"), h
    L[h[0]] = L[h[0]].rstrip()[: -len("| OPEN |")] + f"| {NEW} |"
    return "\n".join(L)


with FI.door_lock(FI.DOOR_LOCK):
    st = P.stat().st_mtime_ns; wc = P.read_bytes().decode("utf-8")
    head = subprocess.run(["git", "-C", str(V), "rev-parse", "HEAD"], capture_output=True, text=True,
                          env=GE.scrubbed()).stdout.strip()
    ht = subprocess.run(["git", "-C", str(V), "show", f"{head}:{REL}"], capture_output=True,
                        env=GE.scrubbed()).stdout.decode("utf-8")
    wa, ha = settle(wc), settle(ht)
    if P.stat().st_mtime_ns != st: raise SystemExit("working copy moved under the lock")
    write_bytes(Path(sys.argv[1]), ha.encode("utf-8")); write_bytes(P, wa.encode("utf-8"))
print(head)
