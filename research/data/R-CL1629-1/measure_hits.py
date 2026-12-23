"""R-CL1629-1 step 1 measurement: the exact G4 private_id hits on each outgoing range (session A2, 2026-12-23).
Reads the two declared targets as scripts/run_backup.py does, the remote head by ls-remote, and lists every
private_id hit as (commit, path, line, kind, sha256 prefix). The value is never printed (S11). Read-only."""
import os, sys, json
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
from adaptive_apex.governance import backup as B
from adaptive_apex.governance.live_root import live_root
import importlib.util
spec = importlib.util.spec_from_file_location("rb", os.path.join(ROOT, "scripts", "run_backup.py"))
rb = importlib.util.module_from_spec(spec); spec.loader.exec_module(rb)
live = str(live_root(ROOT)); vault = os.path.expanduser("~/Documents/AMOS-vault")
private = B.private_values(live)
out = {"armed": len(private), "targets": {}}
for t in rb.targets(live, vault):
    rh, err = B.remote_head(t.path, t.remote, t.ref, ssh=None)
    lh = B._git(t.path, "rev-parse", t.ref).stdout.strip()
    hits = [h for h in B.scan_range(t.path, [f"{rh}..{lh}"] if rh else [lh], private) if h.kind.startswith("private_id")]
    n = B._git(t.path, "rev-list", "--count", f"{rh}..{lh}" if rh else lh).stdout.strip()
    out["targets"][t.name] = {"remote_head": (rh or "")[:12], "local_head": lh[:12], "outgoing": n, "err": err,
                              "hits": [{"commit": h.commit, "path": h.path, "line": h.line, "kind": h.kind,
                                        "sha256_prefix": h.value_sha256[:16]} for h in hits]}
print(json.dumps(out, indent=1))
