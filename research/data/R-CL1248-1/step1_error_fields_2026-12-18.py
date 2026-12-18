"""R-CL1248-1 step 1 (2026-12-18): every error-named field at ANY depth in the
three progress ledgers (loop_stages.LOOPS), non-empty count, and the open run
at the end. Read-only. Usage: py -3.14 <this> <live root> <out.json>"""
import json, os, re, sys
LEDGERS = {"creation": "data/loop_state/bg_progress.jsonl",
           "tester": "data/tester/loop_progress.jsonl",
           "fabric": "data/prospecting/loop_progress.jsonl"}
NAME = re.compile(r"(^error$|_error$|_errors$|^errors$)")

def walk(o, p=""):
    if isinstance(o, dict):
        for k, v in o.items():
            q = f"{p}.{k}" if p else k
            if NAME.search(str(k)):
                yield q, v
            else:
                yield from walk(v, q)
    elif isinstance(o, list):
        for v in o:
            yield from walk(v, p + "[]")

def main(root, out):
    rep = {}
    for loop, rel in LEDGERS.items():
        nonempty, run, seen, rows, last = {}, {}, {}, 0, {}
        with open(os.path.join(root, rel), "rb") as fh:
            for raw in fh:
                if loop == "creation" and b"error" not in raw:
                    rows += 1
                    for f in run: run[f] = 0
                    continue
                try: r = json.loads(raw)
                except ValueError: continue
                if not isinstance(r, dict): continue
                rows += 1
                hit = {}
                for f, v in walk(r):
                    seen[f] = seen.get(f, 0) + 1
                    if v not in (None, "", [], {}, 0, False):
                        hit[f] = v
                for f in set(run) | set(hit):
                    run[f] = run.get(f, 0) + 1 if f in hit else 0
                for f, v in hit.items():
                    nonempty[f] = nonempty.get(f, 0) + 1
                    last[f] = (r.get("cycle_on") or r.get("on") or r.get("ts"), str(v)[:160])
        rep[loop] = {"rows": rows, "fields": {f: {"seen": seen.get(f, 0), "nonempty": nonempty.get(f, 0),
                     "open_run_at_end": run.get(f, 0), "last": last.get(f)} for f in sorted(set(seen) | set(nonempty))}}
    json.dump(rep, open(out, "w", encoding="utf-8"), indent=1, sort_keys=True)
    for loop, r in rep.items():
        print(loop, "rows", r["rows"])
        for f, d in r["fields"].items():
            if d["nonempty"]: print("  ", f, d["nonempty"], "open", d["open_run_at_end"], d["last"])

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
