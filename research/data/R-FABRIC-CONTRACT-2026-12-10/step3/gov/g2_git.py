import json, glob, os, re, sys
S = os.path.dirname(os.path.abspath(__file__))
targets = {"CHFSGD.FOREX":"2026-09-11","CHFZAR.FOREX":"2026-09-11","MXNZAR.FOREX":"2026-09-11","ABBN.SW":"2026-09-11","009150.KO":"2026-09-18","AIQUY.US":"2026-09-18","ATEYY.US":"2026-09-18","CHRW.US":"2026-09-19","DPLM.LSE":"2026-09-21","MCK.US":"2026-09-23","PSO.US":"2026-09-25","ISUS":"2026-08-30"}
order = ["d580002e","045b74be","94af8244","8534875c","b0ee3059","7aabe53d","346b10c3"]
first = {}
for c in order:
    p = os.path.join(S, "git", f"sb_{c}.json")
    try: vs = json.load(open(p, encoding="utf-8"))["verdicts"]
    except Exception as e: print(c, "unreadable", e); continue
    for v in vs:
        if v["instrument"] in targets and v["bucket"] == "approved":
            first.setdefault(v["instrument"], (c, v["screened_on"], v["basis"][:90]))
for t, mv in targets.items():
    f = first.get(t)
    print(t, "move", mv, "earliest approved in git history:", f, "->", ("OK" if f and f[1] <= mv else "VIOLATION/UNPROVEN"))
