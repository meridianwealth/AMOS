"""F345 / CL-1459 (session A13, 2026-12-23): settle the three slice rows CL-1514, CL-1515 and CL-1516, CL-1459's
declared residual carriers, now that every row they held is read and routed. Each Status cell becomes DONE with a
Residual naming the OPEN carriers logged from that slice (the CL-1223 guard's grammar). Applied to the vault
working copy and to HEAD under the door's lock; writes the HEAD-plus-mine blob. Usage: settle_slices.py BLOB_OUT"""
import csv, re, subprocess, sys
sys.path.insert(0, ".")
from adaptive_apex.governance import fault_intake as FI, git_env as GE
from adaptive_apex.governance.vault_path import vault_root
from adaptive_apex.runtime.durable_replace import write_bytes
from pathlib import Path
D = "research/data/R-CL1459/"
slice_of = {}
for sl, f in (("CL-1514", "slice_cl1514_reads.tsv"), ("CL-1515", "slice_cl1515_reads.tsv"), ("CL-1516", "slice_cl1516_reads.tsv")):
    for r in csv.reader(open(D + f, encoding="utf-8"), delimiter="\t"):
        if r and r[0].startswith("CL-"): slice_of[r[0]] = sl
V = vault_root(); REL = "05-build/open-items.md"; P = V / REL
def carriers(text):
    """the OPEN rows whose fault cell names a settled row of each slice as their source"""
    out = {"CL-1514": [], "CL-1515": [], "CL-1516": []}
    for m in re.finditer(r"^\| \*\*(CL-\d+)\*\* \|.*remaining work under settled ((?:CL-\d+(?:, )?)+).*\| OPEN \|\s*$", text, re.M):
        for src in re.findall(r"CL-\d+", m.group(2)):
            sl = slice_of.get(src)
            if sl and m.group(1) not in out[sl]: out[sl].append(m.group(1))
    return out
def settle(text, car):
    L = text.split("\n")
    for sl in ("CL-1514", "CL-1515", "CL-1516"):
        h = [i for i, l in enumerate(L) if l.startswith(f"| **{sl}** |")]
        assert len(h) == 1 and L[h[0]].rstrip().endswith("| OPEN |"), sl
        res = ", ".join(sorted(car[sl], key=lambda s: int(s[3:]))) or "none"
        new = (f"~~OPEN~~ DONE 2026-12-23 (session A13, F345 / CL-1459, ledger addendum 1990): every row of the slice "
               f"read and routed; the work found owed is carried by the OPEN rows logged from it. Residual: {res}")
        L[h[0]] = L[h[0]].rstrip()[: -len("| OPEN |")] + f"| {new} |"
    return "\n".join(L)
with FI.door_lock(FI.DOOR_LOCK):
    st = P.stat().st_mtime_ns; wc = P.read_bytes().decode("utf-8")
    head = subprocess.run(["git", "-C", str(V), "rev-parse", "HEAD"], capture_output=True, text=True, env=GE.scrubbed()).stdout.strip()
    ht = subprocess.run(["git", "-C", str(V), "show", f"{head}:{REL}"], capture_output=True, env=GE.scrubbed()).stdout.decode("utf-8")
    car = carriers(ht); print({k: len(v) for k, v in car.items()})
    wa, ha = settle(wc, car), settle(ht, car)
    if P.stat().st_mtime_ns != st: raise SystemExit("working copy moved under the lock")
    write_bytes(Path(sys.argv[1]), ha.encode("utf-8")); write_bytes(P, wa.encode("utf-8"))
print(head)
