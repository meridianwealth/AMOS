"""CL-335 replay (research/R-CL335-ratchet-vault-pin.md section 4; run from the repo root,
writes nothing): for each repo commit since SINCE that changed the ratchet's
inputs, pair it with the vault commit current at that instant (newest vault
commit with committer time <= the repo commit's) and read the two ratchet
tests' quantities with this HEAD's parser. Prints one row per repo commit."""
import os, re, subprocess, sys, tempfile, tarfile, io, json
from pathlib import Path
sys.path.insert(0, ".")
from adaptive_apex.governance import id_registry as IR
R = Path("."); V = Path(os.path.expanduser("~/Documents/AMOS-vault"))
SINCE = sys.argv[1] if len(sys.argv) > 1 else "2026-10-16"
def git(*a, cwd=R): return subprocess.run(["git", *a], cwd=cwd, capture_output=True, check=True).stdout
commits = git("log", f"--since={SINCE}", "--format=%H %ct", "--reverse", "--",
              "tests/test_one_register.py", "adaptive_apex/governance/id_registry.py").decode().split("\n")
commits = [c.split() for c in commits if c.strip()]
vlog = [l.split() for l in git("log", "--format=%H %ct", cwd=V).decode().split("\n") if l.strip()]
vlog = [(h, int(t)) for h, t in vlog]
def disp_keys(text):
    m = re.search(r"^CL_DISPOSITION: dict = \{\n(.*?)^\}", text, re.S | re.M)
    return set(re.findall(r'^\s+"([0-9]+)":', m.group(1), re.M))
def literal(text):
    m = re.search(r"^UNFOLDED_CL_BASELINE = (\d+)", text, re.M); return int(m.group(1))
cache = {}
def undecl_ids(vh):
    if vh not in cache:
        d = tempfile.mkdtemp(prefix="v335_")
        tarfile.open(fileobj=io.BytesIO(git("archive", vh, "05-build", cwd=V))).extractall(d)
        idx = IR.build_index(Path(d))
        cache[vh] = {i.local for i in idx.issuances if i.prefix == "CL" and i.is_active}
    return cache[vh]
rows = []
for h, t in commits:
    t = int(t)
    try:
        reg = git("show", f"{h}:adaptive_apex/governance/id_registry.py").decode()
        tst = git("show", f"{h}:tests/test_one_register.py").decode()
        dk, lit = disp_keys(reg), literal(tst)
    except Exception as e:
        print(h[:7], "unreadable", type(e).__name__); continue
    vh = next((v for v, vt in vlog if vt <= t), None)
    try:
        act = undecl_ids(vh)
    except Exception as e:
        print(h[:7], "vault", vh[:7], "unparseable", type(e).__name__, str(e)[:80]); continue
    und = sorted(act - dk, key=int)
    n = len(und)
    rows.append({"repo": h[:7], "vault": vh[:7], "literal": lit, "undisposed": n,
                 "shrink_ok": n <= lit, "planted_ok": n == lit})
    print(h[:7], vh[:7], "literal", lit, "undisposed", n, "shrink", "ok" if n <= lit else "RED",
          "planted", "ok" if n == lit else "RED")
tot = len(rows)
print(json.dumps({"commits": tot, "shrink_red": sum(not r["shrink_ok"] for r in rows),
                  "planted_red": sum(not r["planted_ok"] for r in rows)}))
