PROPERTY OF UKAML LTD - CONFIDENTIAL - DO NOT COPY - DO NOT UPLOAD TO EXTERNAL AI - v2.6

# Paper Calibration — Required Before Live Capital

## Goal
Replace synthetic assumptions with measured distributions from IBKR paper:
- slippage (p50/p90/p99)
- fill-fail rate
- partial-fill rate
- latency (p50/p90/p99)

## Quick start (manual samples)
1) Run paper trades for at least 3 days.
2) Export/collect samples and write:
   data/paper_samples.json

Schema:
{
  "slippage_bps": [..],
  "latency_ms": [..],
  "fill_fail": [true/false,..],
  "partial": [true/false,..]
}

3) Run:
python -m adaptive_apex.tools.paper_calibration

Output:
artifacts/paper_calibration.json

## Gate
If FAIL, system should remain NO_TRADE or paper-only.
