"""Break test F292#2 (CL-1698). Run: PYTHONPATH=. py -3.14 research/data/R-CL1698/breaktest_checks.py
Oracle: UTC instant arithmetic by hand (calendar.timegm), never the code under test."""
import ast, calendar, datetime as dt, pathlib
from adaptive_apex.runtime.data_integrity import DataIntegrityGate as G
from adaptive_apex.runtime.evidence_ledger import evidence_instant, EvidenceInstantInvalid

def ev(v):
    try: return evidence_instant(v, field_name="ts").timestamp()
    except EvidenceInstantInvalid: return None

# 1+3. attack the agreement claim, over a varied world: every month 1971..2099 (DST edges included),
# offsets -12:00..+14:00 by 15 minutes, with and without fractions; date-only; naive.
n = wrong_gate = disagree = 0
for year in range(1971, 2100):
    for month in range(1, 13):
        for day in (1, 28):
            base = calendar.timegm((year, month, day, 0, 0, 0))
            cases = [(f"{year:04d}-{month:02d}-{day:02d}", float(base)),
                     (f"{year:04d}-{month:02d}-{day:02d}T00:00:00", None),
                     (f"{year:04d}-{month:02d}-{day:02d}T13:45:00", None)]
            for q in range(-48, 57, 7):
                sign = "+" if q >= 0 else "-"; hh, mm = divmod(abs(q) * 15, 60)
                cases.append((f"{year:04d}-{month:02d}-{day:02d}T13:45:00.250000{sign}{hh:02d}:{mm:02d}",
                              base + 13 * 3600 + 45 * 60 + 0.25 - q * 15 * 60))
            cases.append((f"{year:04d}-{month:02d}-{day:02d}T13:45:00Z", float(base + 13 * 3600 + 45 * 60)))
            for text, want in cases:
                n += 1
                got = G._epoch(text)
                wrong_gate += (got != want)
                disagree += (got != ev(text))
print(f"1/3 agreement over a varied world: {n} cases, gate wrong vs oracle {wrong_gate}, gate != evidence_instant {disagree}")

# 4. the obvious fix (live_bot's convention: naive read as UTC) passes a naive value the
# evidence ledger refuses, so the pipeline's typed raise fires on a bar the gate passes.
def obvious(text):
    d = dt.datetime.fromisoformat(text.replace("Z", "+00:00"))
    if d.tzinfo is None: d = d.replace(tzinfo=dt.timezone.utc)
    return d.timestamp()
t = "2026-07-01T08:00:00"
print(f"4 obvious fix: naive-as-UTC reads {t!r} as {obvious(t)}, evidence_instant -> {ev(t)}: "
      f"the two pipeline readers disagree again ({obvious(t) is not None and ev(t) is None})")

# 7. AST walk: every `.timestamp()` whose receiver is a `fromisoformat(...)` call, and every `_epoch(` caller.
iso_ts, epoch_callers = [], []
for p in sorted(pathlib.Path("adaptive_apex").rglob("*.py")):
    try: tree = ast.parse(p.read_text(encoding="utf-8"))
    except Exception: continue
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr == "timestamp" and isinstance(node.func.value, ast.Call) and \
               isinstance(node.func.value.func, ast.Attribute) and node.func.value.func.attr == "fromisoformat":
                iso_ts.append(f"{p}:{node.lineno}")
            if node.func.attr == "_epoch" and "data_integrity" not in str(p):
                epoch_callers.append(f"{p}:{node.lineno}")
print("7 fromisoformat(...).timestamp() in adaptive_apex:", len(iso_ts)); [print("   ", s) for s in iso_ts]
print("7 ._epoch( callers outside data_integrity.py:", len(epoch_callers)); [print("   ", s) for s in epoch_callers]
