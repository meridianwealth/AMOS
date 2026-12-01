"""F265 / CL-1019: on the LIVE stores, which clusters the runner's stale reader and the dispatcher's REOPENED reading
read stale BEFORE (open_rows_now alone) and AFTER (less check R's fold-noted rows). Reads only.

  py -3.14 research/measure_cl1019_noted_rows.py
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from adaptive_apex.governance import assignments as AS        # noqa: E402
from adaptive_apex.governance import close_queue as CQ        # noqa: E402
from adaptive_apex.governance import dispatcher as D          # noqa: E402
from adaptive_apex.governance import handoff_check as HC      # noqa: E402
from adaptive_apex.governance import live_root as LR          # noqa: E402


def main() -> int:
    spec = importlib.util.spec_from_file_location("_m1019_cq", ROOT / "tools" / "close_queue.py")
    tcq = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tcq)
    live = Path(LR.live_root(None))
    jobs = CQ.fold(CQ.read(CQ.record_path(live)))
    by = tcq._register_open()
    before = tcq.stale_reader(lambda: 0.0, read=lambda: by, noted=lambda c, r: set())
    after = tcq.stale_reader(lambda: 0.0, read=lambda: by, noted=HC.noted_reader())
    queued = sorted((j for j in jobs.values() if j.state == CQ.QUEUED), key=lambda j: j.submitted)
    sb = [j for j in queued if before(j.cluster)]
    sa = [j for j in queued if after(j.cluster)]
    print(f"runner: {len(queued)} QUEUED closes; read stale BEFORE {len(sb)}, AFTER {len(sa)}")
    for j in sb:
        print(f"  {j.id} {j.cluster}: before {before(j.cluster)} after {after(j.cluster)}")
    state = AS.load()
    fc = D._tools_module("fold_clusters")
    rows = D.open_rows_now()
    table = {c.key: c for c in fc.CLUSTERS}
    for name, noted in (("BEFORE", None), ("AFTER", HC.noted_reader())):
        hr = D.held_readings(state, jobs, D.open_rows_reader(table, rows, fc.open_in, noted=noted))
        reo = sorted(k for k, (kind, _w) in hr.items() if kind == D.REOPENED)
        print(f"dispatcher {name}: {len(reo)} REOPENED: {', '.join(reo)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
