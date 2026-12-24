"""F108 (session A9, 2026-12-24): mark CL-1243 and CL-1355 with their evidence. Pattern of
research/data/R-F308/settle_f308.py: the vault working copy and HEAD under the door's lock, writing
the HEAD-plus-mine blob. Usage: settle_f108.py BLOB_OUT BUILD_SHA ADDENDUM"""
import subprocess, sys
sys.path.insert(0, ".")
from adaptive_apex.governance import fault_intake as FI, git_env as GE
from adaptive_apex.governance.vault_path import vault_root
from adaptive_apex.runtime.durable_replace import write_bytes
from pathlib import Path
V = vault_root(); REL = "05-build/open-items.md"; P = V / REL
SHA, ADD = sys.argv[2], sys.argv[3]
COMMON = f"(session A9, F108-ENVIRONMENT-PINS, commit {SHA}, ledger addendum {ADD})"
CELLS = {
 "CL-1243": f"~~OPEN~~ DONE 2026-12-24 {COMMON}: `tools/release.py build` pins the charter on the stamp (`release.record_charter`: its commit, the blob of scripts/check_invariants.py, bridge/serve.py, scripts/check_contract.py, contract/inputs.schema.json, and which differ from that commit), outside the manifest like the environment. In a release that pins it, `l_emitter._identity_gate` runs the checker only when its bytes are the pinned blob, compiled from those bytes in a fresh module (never through the import system, which ran the charter's tracked .pyc); an edited or ABSENT pinned checker BLOCKS the emit with its reason (the gate's own unevaluable-blocks rule); nothing pinned keeps the old skip. The release gate's suite runs with APEX_CHARTER_ROOT naming a temporary COPY of the pinned charter (bridge, scripts, contract; no state, no __pycache__), so the four bridge tests run instead of skipping; `verify` prints and a plain `adopt` refuses a MOVED or ABSENT charter (--interim names it). Plants on f2516d499: an edited, an absent and a pyc-forged checker each read `[]` (gate off). Note research/R-F108-charter-pin-and-bytecode.md. Residual: none in this row (the 'AMOS Bridge' task runs serve.py from the charter tree, an operator act, LIMIT in the note)",
 "CL-1355": f"~~OPEN~~ DONE 2026-12-24 {COMMON}: `release.verify` now reads every file under every __pycache__ (never through a junction) the way this interpreter's SourceLoader does (`release.classify_pyc`: tag, magic, flags, timestamp header against the source's mtime and size, PEP 552 checked and UNCHECKED hash) and fails on any pyc the loader WOULD run whose code differs from a fresh compile of its source (every opt level); STALE, FOREIGN, REJECTED and ORPHAN caches are counted, not refused, and the identity still excludes __pycache__. The same reader covers the release's own environment (F112 copied its RECORD .pyc unhashed) in verify and adopt, and the nightly HC.release.environment reads both between adoptions (AMBER, SHADOW). Measured: r20261207-0ba5bb7 holds 383 cached files (382 HONEST, 1 torn-temp ORPHAN, written on nine days 12-08..12-24), its environment 3,660 (868 HONEST, 2,792 STALE), 0 DIFFERS; the audit's forged-pyc plant reads verify OK on f2516d499 and fails after. Note research/R-F108-charter-pin-and-bytecode.md. Residual: none in this row",
}


def edit(text):
    L = text.split("\n")
    for row, cell in CELLS.items():
        h = [i for i, l in enumerate(L) if l.startswith(f"| **{row}** |")]
        assert len(h) == 1 and L[h[0]].rstrip().endswith("| OPEN |"), (row, h)
        L[h[0]] = L[h[0]].rstrip()[: -len("| OPEN |")] + f"| {cell} |"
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
