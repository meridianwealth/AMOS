"""Does the pipeline's expiry pass reach a PROMOTED or WEAKENED belief? (read during F292 / CL-1245)"""
from adaptive_apex.compliance.universe import InstrumentSpec
from adaptive_apex.runtime.candidate_values import CandidateLedger
from adaptive_apex.runtime.evidence_ledger import EvidenceLedger
from adaptive_apex.runtime.pipeline import RuntimePipeline
import importlib.util, pathlib
spec = importlib.util.spec_from_file_location("t", pathlib.Path("tests/test_cl1245_evidence_expiry_instants.py"))
t = importlib.util.module_from_spec(spec); spec.loader.exec_module(t)
for how in ("ACTIVE", "PROMOTED", "WEAKENED"):
    l = EvidenceLedger(CandidateLedger())
    l.record(evidence_id="E", instrument="BTC-USD", kind="UNIVERSE", effective_at="2026-11-01T00:00:00+00:00",
             recorded_at="2026-11-01T00:00:00+00:00", expires_at="2026-12-02T00:00:00+00:00")
    if how == "PROMOTED": l.promote("E", recorded_at="2026-11-02T00:00:00+00:00", new_observations=("o",))
    if how == "WEAKENED": l.contradict("E", recorded_at="2026-11-02T00:00:00+00:00", observation="o")
    r = RuntimePipeline(evidence_ledger=l).process_market_event(instrument=t._instrument(), market_event=t._event("2026-12-09T08:00:00+00:00"))
    print(f"{how:9s} a week past expiry -> ledger state {l.current('E').state.value}, result.evidence_state {r.evidence_state}")
