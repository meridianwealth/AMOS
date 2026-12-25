"""CL-1698: how each owner reads each ts form today (run on HEAD)."""
import datetime as dt, sys
from adaptive_apex.runtime.data_integrity import DataIntegrityGate as G
from adaptive_apex.runtime.evidence_ledger import evidence_instant, EvidenceInstantInvalid
from adaptive_apex.series.provenance import _timestamp_seconds, ProvenanceMalformed
FORMS = ["2026-07-01", "2026-12-02", "2026-07-01T00:00:00", "2026-07-01T08:00:00",
         "2026-12-02T08:00:00", "2026-07-01T08:00:00Z", "2026-07-01T08:00:00+00:00",
         "2026-07-01T09:00:00+01:00", "1767000000.5", "1767000000123", "1000", "20260701",
         1767000000.5, "nonsense", ""]
def ev(v):
    try: return evidence_instant(v).timestamp()
    except EvidenceInstantInvalid as e: return "REFUSED"
def pv(v):
    try: return _timestamp_seconds(v, "x")
    except Exception as e: return "REFUSED"
print("python", sys.version.split()[0])
print(f"{'form':32} {'gate _epoch':>16} {'evidence_instant':>18} {'provenance':>16}")
for f in FORMS:
    print(f"{f!r:32} {str(G._epoch(f)):>16} {str(ev(f)):>18} {str(pv(f)):>16}")
