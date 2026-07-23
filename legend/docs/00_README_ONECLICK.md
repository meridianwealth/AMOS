PROPERTY OF UKAML LTD - CONFIDENTIAL - DO NOT COPY - DO NOT UPLOAD TO EXTERNAL AI - v2.4

# One-Click Rigorous Simulation Pack (v2.4)
This pack pre-populates everything needed to run a 30-day rigorous simulation **before any APIs are connected**.

## One-click commands
pip install -r requirements.txt
python apex_up.py
python -m adaptive_apex.run_oneclick_program --days 30 --trades_per_day 150 --asset_class CRYPTO

## Output artifacts
artifacts/system_doctor.json
artifacts/synthetic_summary.json
artifacts/proof_bundle.json
data/markets/MANIFEST.json + per-symbol jsonl data

## Rigor
- Synthetic market generation (90 days) with regime blocks
- Synthetic execution costs start **+1.5% worse than typical** and increase weekly
- Stricter gates: EQS>=65, spread hard block 18 bps, entropy blocks earlier
- Purged walk-forward splits stub included and wired (replace with full implementation later)

## Shadow options
- Shadow_2_ExecTight
- Shadow_3_NoTradeAlpha
- Shadow_4_BurstSelective


## IBKR smoke test (when ready)
python -m adaptive_apex.connectors.ibkr_smoke
