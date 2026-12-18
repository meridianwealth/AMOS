"""R-CL1248-1 step 1 (2026-12-18): replay a PAGE option over the three
progress ledgers. A loop is IN ERROR on a row when any error-named field
(error, *_error, *_errors at any depth) is non-empty. An EPISODE is a maximal
run of in-error rows; it pages once when its length reaches N, for N in 2..5.
Also per FIELD. Read-only. Usage: py -3.14 <this> <live root> <out.json>"""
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

def episodes(flags):
    out, s = [], None
    for i, f in enumerate(flags + [False]):
        if f and s is None: s = i
        if not f and s is not None: out.append((s, i - s)); s = None
    return out

def main(root, out):
    rep = {}
    for loop, rel in LEDGERS.items():
        days, union, per = [], [], {}
        with open(os.path.join(root, rel), "rb") as fh:
            for raw in fh:
                hit = set()
                if b"error" in raw:
                    try: r = json.loads(raw)
                    except ValueError: r = None
                    if isinstance(r, dict):
                        hit = {f for f, v in walk(r) if v not in (None, "", [], {}, 0, False)}
                        days.append(r.get("cycle_on"))
                    else: days.append(None)
                else: days.append(None)
                union.append(bool(hit))
                for f in hit: per.setdefault(f, [])
                for f in per: per[f].append(f in hit)
        n_rows = len(union)
        for f in per: per[f] = [False] * (n_rows - len(per[f])) + per[f]
        eu = episodes(union)
        rep[loop] = {"rows": n_rows,
                     "loop_episodes": [{"onset_row": s + 1, "onset_day": days[s], "length": l,
                                        "open": s + l == n_rows} for s, l in eu],
                     "pages_by_N_loop": {N: sum(1 for _, l in eu if l >= N) for N in range(2, 6)},
                     "pages_by_N_field": {N: sum(1 for f in per for _, l in episodes(per[f]) if l >= N)
                                          for N in range(2, 6)}}
    json.dump(rep, open(out, "w", encoding="utf-8"), indent=1, sort_keys=True)
    for loop, r in rep.items():
        print(loop, r["rows"], "loop-pages", r["pages_by_N_loop"], "field-pages", r["pages_by_N_field"])
        for e in r["loop_episodes"]:
            if e["length"] >= 3: print("   ", e)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
