"""R-CL1015-1 step 3: candidate (R) on the store, for each of the close record's 11 hinted test causes.

For each hinted cause (research/measure_cl987_cl1015.py's parser): the hint's commit (the cause's `commit`), its
committer time (code repo, else the vault), and the close output's last-write time as the close's end. Reads the live
test_durations store (test_durations.RECORD_REL) for that node between the two times: clean, whole-file runs, GREEN
(not in `failed`) or RED. Prints counts and the distinct days with a GREEN. Read only.

Usage: py -3.14 research/measure_rcl1015_1_record_check.py [CLOSE_RUNS_DIR]
"""
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import measure_cl987_cl1015 as M  # noqa: E402

STORE = Path("C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/governance/test_durations.jsonl")
VAULT = Path.home() / "Documents" / "AMOS-vault"
REPO = Path(__file__).resolve().parents[1]


def ctime(sha):
    for repo in (REPO, VAULT):
        r = subprocess.run(["git", "-C", str(repo), "log", "-1", "--format=%ct", sha], capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip():
            return int(r.stdout.strip()), repo.name
    return None, None


def main(argv):
    d = Path(argv[1]) if len(argv) > 1 else M.DEFAULT
    rows = [json.loads(x) for x in STORE.open(encoding="utf-8", errors="replace") if x.strip().startswith("{")]
    for f in sorted(d.glob("*.txt")):
        end = f.stat().st_mtime
        for ln in f.read_text(encoding="utf-8", errors="replace").splitlines():
            if not (ln.startswith("RED CAUSE ") and "re-proved here" in ln):
                continue
            c = json.loads(ln[len("RED CAUSE "):])
            node, sha = c["red"], c.get("commit") or ""
            t0, where = ctime(sha)
            if t0 is None:
                print(f"{f.name[:30]} {node[-50:]} hint {sha[:10]}: commit time unknown")
                continue
            fl = node.split("::", 1)[0]
            g = r = 0
            days = set()
            for x in rows:
                t = x.get("t") or 0
                if not (t0 < t < end) or fl not in (x.get("files") or {}):
                    continue
                if not (x.get("whole_files") and x.get("clean")) or x.get("failed_cut"):
                    continue
                if node in (x.get("failed") or []):
                    r += 1
                else:
                    g += 1
                    days.add(dt.datetime.fromtimestamp(t, dt.timezone.utc).date())
            span = (end - t0) / 86400
            print(f"{f.name[:30]} {node.split('::')[-1][:48]:48s} hint {sha[:8]} ({where}) span {span:4.1f} d: "
                  f"GREEN {g:3d} on {len(days)} day(s), RED {r:3d}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
