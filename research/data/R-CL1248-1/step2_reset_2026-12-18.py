"""R-CL1248-1 step 2 (2026-12-18): the SRE Workbook's break, measured. A
consecutive-run rule resets on one clean cycle. Per loop, the union in-error
flags (any error-named field, any depth) are replayed and pages counted under
(i) N consecutive, (ii) N consecutive per FIELD, (iii) K of the last M cycles,
one page per episode (an episode ends after M clean cycles). Fabric and
tester only (creation carries no error field, step 1). Read-only.
Usage: py -3.14 <this> <live root> <out.json>"""
import json, os, re, sys
LEDGERS = {"tester": "data/tester/loop_progress.jsonl",
           "fabric": "data/prospecting/loop_progress.jsonl"}
NAME = re.compile(r"(^error$|_error$|_errors$|^errors$)")

def walk(o, p=""):
    if isinstance(o, dict):
        for k, v in o.items():
            q = f"{p}.{k}" if p else k
            if NAME.search(str(k)): yield q, v
            else: yield from walk(v, q)
    elif isinstance(o, list):
        for v in o: yield from walk(v, p + "[]")

def consec(flags, n):
    pages, run = [], 0
    for i, f in enumerate(flags):
        run = run + 1 if f else 0
        if run == n: pages.append(i - n + 1)
    return pages

def k_of_m(flags, k, m):
    pages, firing, clean = [], False, 0
    for i in range(len(flags)):
        w = flags[max(0, i - m + 1):i + 1]
        if not firing and sum(w) >= k:
            firing = True; pages.append(i)
        clean = 0 if flags[i] else clean + 1
        if firing and clean >= m: firing = False
    return pages

def main(root, out):
    rep = {}
    for loop, rel in LEDGERS.items():
        flags, per, days = [], {}, []
        with open(os.path.join(root, rel), "rb") as fh:
            for raw in fh:
                try: r = json.loads(raw)
                except ValueError: continue
                if not isinstance(r, dict): continue
                hit = {f for f, v in walk(r) if v not in (None, "", [], {}, 0, False)}
                flags.append(bool(hit)); days.append(r.get("cycle_on"))
                for f in hit: per.setdefault(f, [False] * (len(flags) - 1))
                for f in per:
                    if len(per[f]) < len(flags): per[f].append(f in hit)
        res = {"rows": len(flags), "in_error_rows": sum(flags)}
        for n in (2, 3, 5):
            p = consec(flags, n)
            res[f"consec_N{n}_loop"] = [days[i] for i in p]
            res[f"consec_N{n}_field_pages"] = sum(len(consec(v, n)) for v in per.values())
        for k, m in ((3, 5), (3, 10), (5, 10)):
            res[f"k{k}_of_m{m}_loop"] = [days[i] for i in k_of_m(flags, k, m)]
        # the tester's flapping period alone, field-level runs reset
        res["fields_runs_since_2026_12_14"] = {f: max((len(x) for x in "".join("1" if b else "0" for b, d in zip(v, days) if (d or "") >= "2026-12-14").split("0")), default=0) for f, v in per.items()}
        rep[loop] = res
    json.dump(rep, open(out, "w", encoding="utf-8"), indent=1, sort_keys=True)
    for loop, r in rep.items():
        print(loop, json.dumps(r, sort_keys=True)[:1500])

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
