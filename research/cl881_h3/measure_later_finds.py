"""F231 / CL-881 hand #3: re-score the lens after the build (R3 re-scoring).

Read-only. Counts, on the live lens record and the vault register:
  L1  lens rows by kind, before/after the build date (2026-12-02)
  L2  CAUGHT rows by `found` mark
  L3  door rows CL-1034 onward (logged after the build) that name a causing
      build or regression (M4's own pattern, research/measure_r_cl881_1_options.py)
  L4  of those, rows naming a cluster that registered a break test
Usage: py -3.14 research/cl881_h3/measure_later_finds.py --live C:/dev/.../Adaptive_Apex_OneClick_Prod --vault <vault>
"""
import argparse, collections, json, os, re, sys

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--live", required=True); ap.add_argument("--vault", required=True)
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(os.path.join(a.live, "data", "research", "break_tests.jsonl"), encoding="utf-8") if l.strip()]
    k = collections.Counter((r["kind"], "after" if str(r.get("on", "")) >= "2026-12-02" else "before") for r in rows)
    print("L1 lens rows:", len(rows), dict(sorted(k.items())))
    print("L2 caught by found mark:", dict(collections.Counter(r.get("found", "<none>") for r in rows if r["kind"] == "caught")))
    clusters = sorted({r["test_id"].split("#")[0] for r in rows if r["kind"] == "prescribed"})
    text = open(os.path.join(a.vault, "05-build", "open-items.md"), encoding="utf-8", errors="replace").read()
    fault_rows = re.findall(r"^\|\s*\*\*CL-(\d+)\*\*\s*\|(.*)$", text, re.M)
    after = [(int(n), b) for n, b in fault_rows if int(n) >= 1034]
    cause = re.compile(r"(introduced by|redded|regress|from [0-9a-f]{7,}\b|landed [0-9a-f]{7,}|build [0-9a-f]{7,})", re.I)
    named = [(n, b) for n, b in after if cause.search(b)]
    print(f"L3 door rows CL-1034 onward: {len(after)}; naming a causing build or regression: {len(named)}")
    hit = [(n, [c for c in clusters if c in b]) for n, b in named]
    hit = [(n, cs) for n, cs in hit if cs]
    print(f"L4 of those, naming a cluster that registered a break test: {len(hit)}")
    for n, cs in hit:
        print(f"   CL-{n}: {', '.join(cs)}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
