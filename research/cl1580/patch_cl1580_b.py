"""CL-1580 second edit: drop the per-call `now=` (test_cl800 pins the call's signature as having no
parameter that could switch a check off, H2); the injected clock is the only path. CRLF preserved."""
import sys
from pathlib import Path
def patch(path, pairs):
    p = Path(path); raw = p.read_bytes(); nl = "\r\n" if b"\r\n" in raw else "\n"
    text = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in pairs:
        n = text.count(old)
        if n != 1: sys.exit(f"{path}: expected 1, found {n}: {old[:60]!r}")
        text = text.replace(old, new)
    p.write_bytes(text.replace("\n", nl).encode("utf-8")); print("patched", path)
patch("adaptive_apex/runtime/pipeline.py", [
("""    def _gate_now(self, now=None):
        \"\"\"The bound the integrity gate judges an event's `ts` against
        (F345 / CL-1580). An explicit `now` is the caller's and is used as
        given. Otherwise the injected clock, plus
""", """    def _gate_now(self):
        \"\"\"The bound the integrity gate judges an event's `ts` against
        (F345 / CL-1580): the injected clock, plus
"""),
("""        ours would refuse every live bar. PROVISIONAL R-CL1580-1. No clock
        and no `now`: None, and the gate runs no future check.\"\"\"
        if now is not None:
            return now
        if self.clock is None:
""", """        ours would refuse every live bar. PROVISIONAL R-CL1580-1. No clock:
        None, and the gate runs no future check. There is deliberately no
        per-call `now=`: `process_market_event`'s signature carries no
        parameter that could switch a check off (CL-800's H2, pinned by
        tests/test_cl800_venue_identity.py).\"\"\"
        if self.clock is None:
"""),
("""    def observe(self, market_event: dict, *, now=None):
""", """    def observe(self, market_event: dict):
"""),
("""        return self.data_integrity_gate.evaluate(
            market_event, now=self._gate_now(now))
""", """        return self.data_integrity_gate.evaluate(
            market_event, now=self._gate_now())
"""),
("""        market_event: dict,
        *,
        now=None,
    ) -> PipelineResult:
        # `now` (F345 / CL-1580): the decision clock for this one event,
        # threaded by the caller; else the injected `clock`; else none.
        # Only the integrity gate reads it (`_gate_now`).
        symbol""", """        market_event: dict,
    ) -> PipelineResult:
        symbol"""),
("""        integrity = self.data_integrity_gate.evaluate(
            market_event, now=self._gate_now(now))
""", """        integrity = self.data_integrity_gate.evaluate(
            market_event, now=self._gate_now())
"""),
])
