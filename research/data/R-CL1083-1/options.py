import sys, json, re
sys.path.insert(0, ".")
from adaptive_apex.alerts import rulings as RL
from adaptive_apex.governance.vault_path import vault_root
from adaptive_apex.governance import provisional_build as PB
cl = json.load(open(sys.argv[1]))
want = {r for v in cl.values() for r in v["open"]}
cells = {}
for c in RL._fault_rows(str(vault_root())):
    cid = c[0].strip("| *")
    if cid in want: cells[cid] = list(c)
TAGC = {"SHARIA","COMPLIANCE","LIVE","LIVE PATH","LIVE-PATH","LIVE ORDER","LIVE MONEY","LIVE PATH CHECKS","SIZING","SIZER",
        "CAPITAL","ALLOCATION","EXECUTION","MONEY PATH","RISK LIMIT","UNIVERSE"}
LOCUS = re.compile(r"(compliance/|execution/live_|execution/order_session|runtime/(sizing|kill_|live_|capital_state|money_path|order_)|"
                   r"run_live_|testing/(evidence_sizing|capital_framework|t2_live_gate)|_sizing\.py)")
MENTION = re.compile(r"~~.*?~~|\"[^\"]*\"|“[^”]*”|(?<![A-Za-z])'[^']*'(?![A-Za-z])|(?<!\*)\*(?!\*)[^*]+\*(?!\*)")
def words(text):
    out = []
    for p in (PB.SHARIA_WORDS, PB.MONEY_WORDS):
        out += [m.group(0).lower() for m in p.finditer(text)]
    return out
def tagwide(c):
    t = PB.tag_of(c[1]) or ""
    return any(x.strip() in TAGC for x in t.split("/"))
def row(opt, c):
    if c is None: return ["unread"]
    subj = [c[1], c[2], c[7] if len(c) > 7 else ""]
    if opt == "O1": return [x for x in PB.kept_kinds("F0", {"r": c})]
    if opt == "O2": return (["tag"] if tagwide(c) else []) + words(" ".join(subj))
    if opt == "O3":
        return (["tag"] if tagwide(c) else []) + (["locus"] if LOCUS.search(c[2]) else []) + words(MENTION.sub(" ", " ".join(subj)))
    if opt == "O4": return (["tag"] if tagwide(c) else []) + (["locus"] if LOCUS.search(c[2]) else [])
res = {}
for opt in ("O1","O2","O3","O4"):
    kept = {k for k, v in cl.items() if k.startswith("F203-") or any(row(opt, cells.get(r)) for r in v["open"])}
    res[opt] = kept
    print(opt, "clusters kept", len(kept), "of", len(cl))
rk = {o: {r for r in want if row(o, cells.get(r))} for o in res}
for o in rk: print(o, "rows kept", len(rk[o]), "of", len(want))
print("\nROWS kept by O1 not O3:")
for r in sorted(rk["O1"] - rk["O3"], key=lambda x: int(x[3:])):
    c = cells[r]; print(r, "|", PB.tag_of(c[1]), "|", c[1][:220].replace("\n"," "))
print("\nROWS kept by O3 not O1:")
for r in sorted(rk["O3"] - rk["O1"], key=lambda x: int(x[3:])):
    c = cells[r]; print(r, "|", row("O3", c), "|", c[1][:160])
print("\nCLUSTERS O1 not O3:", sorted(res["O1"] - res["O3"]))
print("CLUSTERS O3 not O1:", sorted(res["O3"] - res["O1"]))
