"""F292 break test #1 (session A1): three lens items as runnable checks.

1. vary the world size: every UTC offset from -12:00 to +14:00 in 15-minute steps, an as_of placed at
   -2 h .. +2 h (15-minute steps) around a 00:00Z expiry, plus epoch and date-only forms; the built
   comparison against an oracle of UTC instant arithmetic, and the HEAD text rule against the same oracle.
2. the obvious fix: read both sides with `datetime.fromisoformat(...).timestamp()`, the integrity gate's
   reader. On this host it places a July date-only or naive value one hour early, so it is wrong.
3. walk on the AST: every call of `.expire(` and every `expires_at=` keyword in adaptive_apex/, scripts/,
   tools/ and tests/, listed by file:line.
"""
import ast, datetime as dt, pathlib
from adaptive_apex.runtime.candidate_values import CandidateLedger
from adaptive_apex.runtime.evidence_ledger import EvidenceLedger
from adaptive_apex.runtime.data_integrity import DataIntegrityGate
U = dt.timezone.utc

def built(exp, as_of):
    l = EvidenceLedger(CandidateLedger())
    l.record(evidence_id="E", instrument="X", kind="UNIVERSE", effective_at="2026-01-01T00:00:00+00:00",
             recorded_at="2026-01-01T00:00:00+00:00", expires_at=exp)
    return l.expire("E", recorded_at="r", as_of=as_of) is not None

cases = wrong_built = wrong_text = 0
for exp_txt, exp_at in (("2026-07-02T00:00:00+00:00", dt.datetime(2026, 7, 2, tzinfo=U)),
                        ("2026-07-02T00:00:00Z", dt.datetime(2026, 7, 2, tzinfo=U)),
                        ("2026-07-02", dt.datetime(2026, 7, 2, tzinfo=U))):
    for off_q in range(-48, 57):
        tz = dt.timezone(dt.timedelta(minutes=15 * off_q))
        for step in range(-8, 9):
            instant = exp_at + dt.timedelta(minutes=15 * step)
            for as_of in (instant.astimezone(tz).isoformat(), instant.timestamp()):
                truth = instant >= exp_at
                cases += 1
                wrong_built += built(exp_txt, as_of) != truth
                wrong_text += (not (str(as_of) < exp_txt)) != truth
print(f"world: {cases} cases (3 expiry forms x 105 offsets x 17 placements x 2 as_of forms); "
      f"built wrong {wrong_built}; HEAD text rule wrong {wrong_text}")

g = DataIntegrityGate._epoch
for v in ("2026-07-02", "2026-07-02T00:00:00", "2026-12-02", "2026-12-02T00:00:00"):
    day = dt.date.fromisoformat(v[:10])
    utc_midnight = dt.datetime(day.year, day.month, day.day, tzinfo=U).timestamp()
    print(f"obvious fix (gate reader) on {v!r}: {g(v) - utc_midnight:+.0f} s from 00:00 UTC")

hits = []
for root in ("adaptive_apex", "scripts", "tools", "tests"):
    for p in pathlib.Path(root).rglob("*.py"):
        try:
            tree = ast.parse(p.read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeDecodeError):
            continue
        for n in ast.walk(tree):
            if isinstance(n, ast.Call):
                f = n.func
                if isinstance(f, ast.Attribute) and f.attr == "expire":
                    hits.append(f"{p.as_posix()}:{n.lineno} .expire(")
                if any(k.arg == "expires_at" for k in n.keywords):
                    hits.append(f"{p.as_posix()}:{n.lineno} expires_at=")
print("ast:", len(hits), "call sites")
for h in sorted(hits):
    print("  ", h)
