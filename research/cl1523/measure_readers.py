"""CL-1523 measurement (F35, session A12, 2026-12-23): which ledger addenda MAKE a provisional, read three ways.

today      governance_interval.made_provisional as shipped
candidate  A13's gate reader (scripts/mc_cl1459_ask_carrier.py): today OR a PROVISIONAL within 80 chars of an R-id
first      candidate, but an addendum whose PROVISIONAL R-ids were ALL already made by an earlier addendum is a
           reference to them, not a new provisional (the build's rule)
For each id made only under `candidate`, it also reports whether a later addendum's RULINGS or body names the R-id
beside a confirm word (ratified / confirmed / RULED / accepted). Read-only."""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from adaptive_apex.health import governance_interval as G
LED = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("MILESTONE_LEDGER.md")
text = LED.read_bytes().decode("utf-8", "replace")
RID = re.compile(r"(?<![\w-])R-[A-Z][A-Z0-9]*-\d+[a-z]?(?![\w-])")
NEAR = re.compile(r"\bPROVISIONAL\b[^.;]{0,80}\bR-[A-Z0-9]+-\d+|\bR-[A-Z0-9]+-\d+\b[^.;]{0,80}\bPROVISIONAL\b")
def prov_ids(line):
    out = set()
    for m in re.finditer(r"\bPROVISIONAL\b", line):
        lo = line.rfind(".", 0, m.start()); lo = max(lo, line.rfind(";", 0, m.start()), m.start() - 80)
        hi = [x for x in (line.find(".", m.end()), line.find(";", m.end())) if x != -1]
        hi = min(hi + [m.end() + 80])
        out |= set(RID.findall(line[max(lo, 0):hi]))
    return out
today, cand, first, seen = [], [], [], set()
rl = {}
for n, body in G._addenda(text):
    if n < G.LEDGER_FROM: continue
    m = G._RULINGS_LINE.search(body)
    if not m: continue
    line = " ".join(m.group(1).split()); rl[n] = (line, body)
    t = G.made_provisional(line); c = t or bool(NEAR.search(line)); ids = prov_ids(line)
    f = t or bool(ids - seen)
    if t: today.append(n)
    if c: cand.append(n)
    if f: first.append(n); seen |= ids | set(RID.findall(line))
    else: seen |= ids
only_c = [n for n in cand if n not in today]
refs = [n for n in only_c if n not in first]
print(f"made: today {len(today)}, candidate {len(cand)} (+{len(only_c)}), first-mention {len(first)} (+{len(first)-len(today)})")
print(f"candidate-only addenda read as REFERENCES by first-mention: {len(refs)}: {refs}")
CONF = re.compile(r"\b(ratified|confirmed|RULED|accepted)\b")
later_conf = 0
for n in [x for x in first if x not in today]:
    ids = prov_ids(rl[n][0])
    hit = sorted({i for i in ids for k, (l, b) in rl.items() if k > n and i in b and any(CONF.search(s) for s in re.split(r"(?<=[.;])\s+|\n", b) if i in s)})
    later_conf += bool(hit)
    print(f"  ADD-{n}: ids {sorted(ids)}; a later sentence names one beside a confirm word: {hit or 'none'}")
print(f"new made addenda with a later confirm-word sentence naming an id: {later_conf}")
