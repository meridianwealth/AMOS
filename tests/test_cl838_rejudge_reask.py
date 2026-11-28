"""CL-838 (K14, F176) — the continuous re-ask gate read the LAST `|` token of
a done key as its asked date.

The defect (ledger addendum 1302): "the continuous re-ask gate reads the last
`|` token of a done key as its asked date, so a CL-697 admission key
`<cell>|rejudge-<id>` sorts above every bar date and the base is never
re-asked." In `run_cell_pipeline`: `dated = sorted(d.rsplit("|", 1)[1] for d
in prior ...)`; "rejudge-B1" > "2026-..." lexically, and `needs_reask` then
reads the data as never having advanced.

The mechanism: `batch_control.asked_date(key)` is the one reader of a done
key's asked date. A re-judge admission counts as an ask on ITS data date (it
is "an ordinary on-time judgement", 389323d5); a token that is not a date is
never read as one. Measured on the live store 2026-11-19: 487,845 progress
rows, 0 with a non-date last token (latent).
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from adaptive_apex.research import batch_control as bc  # noqa: E402

BASE = "AMD.US|momentum"


def _gate_dates(done, base=BASE):
    """The gate's own expression, as `run_cell_pipeline` now writes it."""
    prior = [d for d in done if d == base or d.startswith(base + "|")]
    return sorted(x for x in (bc.asked_date(d) for d in prior
                              if "|" in d[len(base):] and d != base) if x)


def test_plant_a_rejudge_key_does_not_block_the_base_forever():
    import scripts.loop_background as lb
    rj = bc.rejudge_cell_key(f"{BASE}|2026-11-02", "W2026-45")
    done = {f"{BASE}|2026-11-02", rj}
    dated = _gate_dates(done)
    assert dated == ["2026-11-02", "2026-11-02"]
    series = [f"2026-11-{d:02d}" for d in range(1, 30)]
    assert lb.needs_reask(dated, series, 21) is True


def test_plant_the_rejudge_counts_as_an_ask_on_its_own_data_date():
    rj = bc.rejudge_cell_key(f"{BASE}|2026-11-20", "W2026-46")
    assert bc.asked_date(rj) == "2026-11-20"
    assert _gate_dates({f"{BASE}|2026-11-02", rj})[-1] == "2026-11-20"


def test_plant_a_non_date_token_is_never_read_as_a_date():
    assert bc.asked_date(f"{BASE}|@1h") is None
    assert bc.asked_date(f"{BASE}|rejudge-W1") is None      # one-shot: no date
    assert bc.asked_date(BASE) is None
    assert bc.asked_date("") is None


def test_twin_ordinary_dated_keys_read_as_before():
    for d in (f"{BASE}|2026-11-02", f"{BASE}|@1h|2026-11-02",
              f"{BASE}|2026-11-02T14:00"):
        assert bc.asked_date(d) == d.rsplit("|", 1)[1]
    done = {f"{BASE}|2026-10-01", f"{BASE}|2026-11-02"}
    assert _gate_dates(done) == ["2026-10-01", "2026-11-02"]


def test_the_pipeline_reads_asked_dates_only_through_the_one_reader():
    src = (REPO / "scripts" / "loop_background.py").read_text(encoding="utf-8")
    fn = next(n for n in ast.parse(src).body
              if isinstance(n, ast.FunctionDef) and n.name == "run_cell_pipeline")
    body = ast.get_source_segment(src, fn)
    assert 'rsplit("|", 1)[1]' not in body
    assert body.count("asked_date(") >= 2
