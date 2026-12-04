"""R-CL1065 step 3: is step 1's rise in held-out passes by order of use WEAR, or code age and family mix?

Read-only, stdout only (session A10, 2026-12-04). The held-out door is g1 `sample_sufficiency`. Order of use is
counted per (instrument, interval) in run order, as in step 1. Strata: the row's convention_version, its family,
and its run month. Under no read-back, the pass rate within a stratum should not rise with the order of use.
"""
import collections
import json
import pathlib

LIVE = pathlib.Path(r"C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod")


def rows(p):
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


def main():
    judged = rows(LIVE / "data/loop_state/bg_failures.jsonl") + rows(LIVE / "data/loop_state/bg_passes.jsonl")
    per = collections.defaultdict(list)
    for r in judged:
        per[(r.get("instrument"), r.get("interval") or "?")].append(r)
    tagged = []
    for v in per.values():
        v.sort(key=lambda r: str(r.get("run_on") or ""))
        for i, r in enumerate(v, 1):
            d = (r.get("g1_doors") or {}).get("sample_sufficiency")
            if d in ("PASSED", "FAILED"):
                tagged.append((i, d == "PASSED", r))
    band = lambda i: "1st" if i == 1 else ("2-5" if i <= 5 else ("6-20" if i <= 20 else "21+"))
    for name, key in (("convention_version", lambda r: str(r.get("convention_version"))),
                      ("run month", lambda r: str(r.get("run_on") or "")[:7]),
                      ("family", lambda r: str(r.get("family")))):
        print("==== by", name)
        cells = collections.defaultdict(lambda: collections.defaultdict(lambda: [0, 0]))
        for i, ok, r in tagged:
            c = cells[key(r)][band(i)]
            c[0] += 1
            c[1] += ok
        for k in sorted(cells, key=lambda k: -sum(x[0] for x in cells[k].values()))[:8]:
            line = "  ".join(f"{b}: {cells[k][b][1]}/{cells[k][b][0]}" + (f" ({cells[k][b][1] / cells[k][b][0]:.1%})" if cells[k][b][0] else "")
                             for b in ("1st", "2-5", "6-20", "21+"))
            print(f"  {k[:28]:28s} {line}")


if __name__ == "__main__":
    main()
