import sys, json, re
exec(open(sys.argv[2], encoding="utf-8").read().split("res = {}")[0])
truth = {d["id"]: d["label"] for d in json.load(open(sys.argv[3], encoding="utf-8"))}
STRUCK = re.compile(r"~~.*?~~", re.S)
S_STRONG = re.compile(r"\b(sharia|shari'?ah|halal|haram|g1-?cert|purification|aaoifi|compliant|riba|gharar)\b", re.I)
S_AMB = re.compile(r"\b(screened|screening|compliance|look-?through)\b", re.I)
M_STRONG = re.compile(r"\b(live orders?|live money|real money|venue execution|venue orders?|order sender|kill[- ]switch(?:es)?|kelly|position size|sizing|deposit|fiat)\b", re.I)
M_AMB = re.compile(r"\b(capital|allocation|notional|entitlement|order path)\b", re.I)
def O5(c):
    t = MENTION.sub(" ", " ".join(c))
    return tagwide(c) or bool(LOCUS.search(c[2])) or bool(words(t))
def O6(c):
    allt = STRUCK.sub(" ", " ".join(c))
    subj = MENTION.sub(" ", " ".join([c[1], c[2], c[7] if len(c) > 7 else ""]))
    return (tagwide(c) or bool(LOCUS.search(c[2])) or bool(S_STRONG.search(allt)) or bool(M_STRONG.search(allt))
            or bool(S_AMB.search(subj)) or bool(M_AMB.search(subj)))
def O7(c):  # O6 with ambiguous words anywhere unstruck but mention-stripped
    allt = STRUCK.sub(" ", " ".join(c)); m = MENTION.sub(" ", allt)
    return (tagwide(c) or bool(LOCUS.search(c[2])) or bool(S_STRONG.search(allt)) or bool(M_STRONG.search(allt))
            or bool(S_AMB.search(m)) or bool(M_AMB.search(m)))
F = {"O1": lambda c: bool(row("O1", c)), "O2": lambda c: bool(row("O2", c)), "O3": lambda c: bool(row("O3", c)),
     "O4": lambda c: bool(row("O4", c)), "O5": O5, "O6": O6, "O7": O7}
must = {r for r, l in truth.items() if l != "NOT"}
print("truth: must-keep", len(must), "NOT", sum(1 for l in truth.values() if l == "NOT"))
detail = {}
for o, f in F.items():
    k = {r for r in truth if f(cells[r])}
    miss = sorted(must - k, key=lambda x: int(x[3:])); fh = sorted(k - must, key=lambda x: int(x[3:]))
    # cluster level
    cmust = {kk for kk, v in cl.items() if kk.startswith("F203-") or any(r in must for r in v["open"])}
    ck = {kk for kk, v in cl.items() if kk.startswith("F203-") or any(f(cells[r]) for r in v["open"] if r in cells)}
    print(f"{o}: rows kept {len(k)} miss {len(miss)} falsehit {len(fh)} | clusters kept {len(ck)} miss {len(cmust-ck)} falsekeep {len(ck-cmust)} (must {len(cmust)})")
    detail[o] = {"miss": miss, "falsehit": fh, "cmiss": sorted(cmust-ck), "cfalse": sorted(ck-cmust)}
from adaptive_apex.governance.gate_report import write_record
write_record(json.dumps(detail, indent=1, ensure_ascii=False), sys.argv[4])
for o in ("O1", "O6", "O7"): print(o, "MISS", detail[o]["miss"], "CMISS", detail[o]["cmiss"])
print("O1 cfalse", detail["O1"]["cfalse"]); print("O6 cfalse", detail["O6"]["cfalse"])
