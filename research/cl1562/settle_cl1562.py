"""F345 (session A13, 2026-12-24): (1) mark CL-1562 DONE with its evidence; (2) append to CL-1575's EVIDENCE cell
the dated note amos-assistant relayed from A12 plus A13's own reading (its Status stays OPEN). Vault working copy
and HEAD under the door's lock; writes the HEAD-plus-mine blob. Pattern of research/cl1634/settle_cl1634.py.
Usage: settle_cl1562.py BLOB_OUT"""
import subprocess, sys
sys.path.insert(0, ".")
from adaptive_apex.governance import fault_intake as FI, git_env as GE
from adaptive_apex.governance.vault_path import vault_root
from adaptive_apex.runtime.durable_replace import write_bytes
from pathlib import Path
V = vault_root(); REL = "05-build/open-items.md"; P = V / REL
DONE = ("~~OPEN~~ DONE 2026-12-24 (session A13, F345 / CL-1562, commit 219e7670, ledger addendum 2029): "
        "governance_interval settles a provisional by the ids its RULINGS line defines, whatever wording made it, "
        "and reads a ratification in a dated note inside its own addendum (any later open mention still "
        "outranks it); live ledger unsettled 177 -> 165, 12 newly settled (811 1088 1139 1140 1152 1159 1182 1202 "
        "1244 1584 1628 1659), each read by hand as a recorded ruling, none newly unsettled; proof "
        "tests/test_cl1562_ratified_provisionals_settle.py 9/9 (4 plants failed on 3c07cdeb), note "
        "research/R-CL1562-ratified-provisionals-settle.md. Residual: none")
NOTE_1575 = (" *Dated note 2026-12-24 (session A13; evidence relayed by amos-assistant from A12, each item "
             "checked on the live tree):* data/cache/ARB-USD_CC_daily.csv with its provenance sidecar (EODHD, fetched "
             "2026-12-08, 4,147 bars, first 2015-05-21, first close 0.006707); prospecting/sentinel.py names ARB a "
             "ticker collision since the first live tick 2026-09-01; crypto_screening.group_of('ARB') is A (screened, "
             "spot-route). A13's own reading: series/sibling_identity.reading_for('ARB-USD.CC') reads 13 of 15 measured "
             "quarters CONTRADICTED (2023Q2, 2024Q1..2026Q4), and the daily file's last close 0.000629 sits ~165x "
             "under the venue's 0.1039 (2026-12-23), so the daily file reads as the other token over its WHOLE span, "
             "not only before 2023. The creation loop's data gate already REFUSES ARB-USD.CC@1d@eodhd on splice_seam "
             "(GATING, largest single-bar log return 8.00, repair REFUSED) and judges only the Binance files; what stays open is any "
             "reader of the daily file that does not pass the gate (research/R-CL1575-arb-usd-identity.md).")


def edit(text):
    L = text.split("\n")
    h = [i for i, l in enumerate(L) if l.startswith("| **CL-1562** |")]
    assert len(h) == 1 and L[h[0]].rstrip().endswith("| OPEN |"), h
    L[h[0]] = L[h[0]].rstrip()[: -len("| OPEN |")] + f"| {DONE} |"
    h = [i for i, l in enumerate(L) if l.startswith("| **CL-1575** |")]
    assert len(h) == 1 and L[h[0]].rstrip().endswith("| OPEN |"), h
    cells = L[h[0]].split(" | ")
    k = [i for i, c in enumerate(cells) if c.startswith("read 2026-12-22, session A13")]
    assert len(k) == 1, k
    cells[k[0]] = cells[k[0]] + NOTE_1575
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
