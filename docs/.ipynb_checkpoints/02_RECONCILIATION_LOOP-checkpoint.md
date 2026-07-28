PROPERTY OF UKAML LTD - CONFIDENTIAL - DO NOT COPY - DO NOT UPLOAD TO EXTERNAL AI - v2.6

# Reconciliation Loop (State Sync) — Required for Live

## What it does
- Pulls broker truth: account/positions/orders/fills
- Compares to expected strategy state
- Classifies drift: INFO/WARN/CRITICAL/FATAL
- Auto-repairs safely: cancel unknown working orders
- Fail-closed: blocks trading when drift is CRITICAL/FATAL or broker snapshot is stale

## Run guard (pre-live)
python -m adaptive_apex.run_live_guard

Artifacts:
- artifacts/reconciliation.json
- artifacts/paper_calibration.json (if enabled)

## Implementation TODO
In `adaptive_apex/connectors/ibkr_state_provider.py` map the working IBKR endpoints for:
- account summary
- positions
- orders
- fills/executions
