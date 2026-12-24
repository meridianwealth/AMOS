"""F345 (session A13, 2026-12-24): (1) mark CL-1575 DONE, Residual CL-1612; (2) append to CL-1612's EVIDENCE
cell the collision-class measurement its builder needs. Vault working copy and HEAD under the door's lock;
writes the HEAD-plus-mine blob. Pattern of research/cl1562/settle_cl1562.py. Usage: settle_cl1575.py BLOB_OUT"""
import subprocess, sys
sys.path.insert(0, ".")
from adaptive_apex.governance import fault_intake as FI, git_env as GE
from adaptive_apex.governance.vault_path import vault_root
from adaptive_apex.runtime.durable_replace import write_bytes
from pathlib import Path
V = vault_root(); REL = "05-build/open-items.md"; P = V / REL
DONE = ("~~OPEN~~ DONE 2026-12-24 (session A13, F345 / CL-1575, ledger addendum 2030, no build): the identity "
        "question is answered. ARB-USD_CC_daily.csv is Arbitrum only 2023-07-19..2023-12-06 and the other token "
        "everywhere else (frozen at 0.000629 since 2026-07-31), so the 9 zero-volume 2015-16 bars are the other "
        "token's; the data gate REFUSES the whole file (splice_seam, identity, frozen_feed GATING) and creation "
        "judges ARB only on its Binance files; no ungated reader ranks or backtests it. A re-sourced ARB daily "
        "moves no verdict: ARB's venue history is 3.76y, under the 4.81y depth line its four Binance cells already "
        "park on. Across the class, 20 of 21 crypto collision dailies are refused and the 21st (BTT) is the "
        "witnessed file; the cure for those refused (a venue-sourced daily, never an EODHD refetch) is CL-1612's. "
        "Note research/R-CL1575-arb-usd-identity.md, measurement research/cl1575/measure_collisions.out. "
        "Residual: CL-1612")
NOTE_1612 = (" *Dated note 2026-12-24 (session A13, F345 / CL-1575, ledger addendum 2030):* the parked series "
             "this route serves include 20 crypto daily files that are ANOTHER token under the coin's ticker "
             "(CL-415 collisions), refused by the data gate on identity, splice_seam or stale_age_days; an EODHD "
             "refetch cannot cure them (the vendor serves the same other token), only a venue-sourced daily can. "
             "9 of the 20 belong to coins whose venue 1h history clears the 4.81y depth line (GTC LIT LUNA MASK "
             "ONE RARE STX SUPER UNI; LIT's venue file ends 2025-02-10 and LUNA's crosses the 2022 re-issue), so "
             "about 7 coins lose a judgeable 1d cell today; ARB (3.76y) is not among them "
             "(research/cl1575/measure_collisions.out).")


def edit(text):
    L = text.split("\n")
    h = [i for i, l in enumerate(L) if l.startswith("| **CL-1575** |")]
    assert len(h) == 1 and L[h[0]].rstrip().endswith("| OPEN |"), h
    L[h[0]] = L[h[0]].rstrip()[: -len("| OPEN |")] + f"| {DONE} |"
    h = [i for i, l in enumerate(L) if l.startswith("| **CL-1612** |")]
    assert len(h) == 1 and L[h[0]].rstrip().endswith("| OPEN |"), h
    cells = L[h[0]].split(" | ")
    k = [i for i, c in enumerate(cells) if c.startswith("read 2026-12-23, session A13")]
    assert len(k) == 1, k
    cells[k[0]] = cells[k[0]] + NOTE_1612
    L[h[0]] = " | ".join(cells)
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
