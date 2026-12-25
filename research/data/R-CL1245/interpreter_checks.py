"""F292 / CL-1245: the Python datetime facts the note relies on, measured on this interpreter
(the doc text came back summarised, so it is checked here rather than quoted)."""
import datetime as dt, sys
from adaptive_apex.runtime.data_integrity import DataIntegrityGate
print("python", sys.version.split()[0])
a = dt.datetime(2026, 12, 2, tzinfo=dt.timezone.utc); n = dt.datetime(2026, 12, 2)
print("naive == aware:", n == a)
try: n < a; print("naive < aware: no error")
except TypeError as e: print("naive < aware: TypeError:", e)
print("fromisoformat Z:", dt.datetime.fromisoformat("2026-12-02T00:00:00Z"))
print("fromisoformat date-only gives naive datetime:", dt.datetime.fromisoformat("2026-12-02").tzinfo)
g = DataIntegrityGate._epoch
print("gate epoch naive    :", g("2026-12-02T00:00:00"))
print("gate epoch +00:00   :", g("2026-12-02T00:00:00+00:00"))
print("gate naive minus utc (s):", g("2026-12-02T00:00:00") - g("2026-12-02T00:00:00+00:00"))
print("gate epoch date-only:", g("2026-12-02"), "vs utc midnight", g("2026-12-02T00:00:00+00:00"))
print("gate epoch nonsense :", g("nonsense"))
print("JULY gate naive minus utc (s):", g("2026-07-01T00:00:00") - g("2026-07-01T00:00:00+00:00"))
print("JULY gate date-only minus utc midnight (s):", g("2026-07-01") - g("2026-07-01T00:00:00+00:00"))
