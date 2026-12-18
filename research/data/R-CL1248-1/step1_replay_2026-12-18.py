"""R-CL1248-1 step 1 (re-run 2026-12-18, three ledgers): replay each option ALONE over the live progress ledgers.

Usage: py -3.14 research/data/R-CL1248-1/step1_replay.py <live root> <out.json>
Read-only. Each option is evaluated after every row arrives (the alert poll
sees the ledger as it stood), so 'pages' is what that option would have sent.
"""
import json, os, re, sys

LEDGERS = {"fabric": "data/prospecting/loop_progress.jsonl", "creation": "data/loop_state/bg_progress.jsonl",
           "tester": "data/tester/loop_progress.jsonl"}
N = 3                      # tester_station_failing's STATION_FAILING_N, reused
TESTER_PAGED = {"t0_rc", "t1_rc", "t2_rc"}   # already paged by rules.py
GRAMMAR = re.compile(r"(_error|_errors|_rc)$")


def rows_of(path):
    out = []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip().strip("\x00")
            if not line:
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if isinstance(r, dict):
                out.append(r)
    return out


def failed_fields(row, mode):
    """mode 'grammar': top-level keys by name grammar; 'hand': the two fabric
    fields named in the register row and CL-1155 only."""
    out = set()
    for k, v in row.items():
        if mode == "hand" and k not in ("presence_refresh_error", "tick_rc"):
            continue
        if mode == "grammar" and not GRAMMAR.search(k):
            continue
        if k.endswith("_rc"):
            if v not in (0, None):
                out.add(k)
        elif v not in (None, "", [], {}, 0, False):
            out.add(k)
    return out


def runs(rows, mode):
    """Every maximal run of consecutive rows carrying the same failed field."""
    res, cur = [], {}
    for i, r in enumerate(rows):
        f = failed_fields(r, mode)
        for k in list(cur):
            if k not in f:
                s = cur.pop(k)
                res.append({"field": k, "onset_row": s + 1, "onset_day": rows[s].get("cycle_on"),
                            "length": i - s, "open": False})
        for k in f:
            cur.setdefault(k, i)
    for k, s in cur.items():
        res.append({"field": k, "onset_row": s + 1, "onset_day": rows[s].get("cycle_on"),
                    "length": len(rows) - s, "open": True})
    return sorted(res, key=lambda x: x["onset_row"])


def main(root, out):
    report = {"N": N}
    for loop, rel in LEDGERS.items():
        rows = rows_of(os.path.join(root, rel))
        g = runs(rows, "grammar")
        h = runs(rows, "hand") if loop == "fabric" else []
        pageable = [x for x in g if x["length"] >= N
                    and not (loop == "tester" and x["field"] in TESTER_PAGED)]
        report[loop] = {
            "rows": len(rows),
            "grammar_runs": g,
            "O1_pages_grammar": pageable,
            "O4_pages_hand": [x for x in h if x["length"] >= N],
            "short_runs_not_paged": [x for x in g if x["length"] < N],
            "fields_matched_by_grammar": sorted({x["field"] for x in g}),
            "top_level_keys_seen": sorted({k for r in rows for k in r}),
        }
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=1, sort_keys=True)
    for loop in LEDGERS:
        r = report[loop]
        print(loop, "rows", r["rows"], "matched", r["fields_matched_by_grammar"])
        for x in r["grammar_runs"]:
            print("  ", x)
        print("  O1 pages", len(r["O1_pages_grammar"]), "O4 pages", len(r["O4_pages_hand"]))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
