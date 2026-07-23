PROPERTY OF UKAML LTD - CONFIDENTIAL - DO NOT COPY - DO NOT UPLOAD TO EXTERNAL AI - v2.5

# IBKR Connector (Client Portal Gateway) — One-Click Enablement

## What you need
- IBKR account with paper trading enabled (recommended first)
- IBKR Client Portal Gateway running locally
- Gateway URL (default: http://127.0.0.1:5000)

## Smoke test (must pass before any orders)
1) Start gateway
2) Login in browser/session
3) Run:
   python -m adaptive_apex.connectors.ibkr_smoke

Expected:
- artifacts/ibkr_smoke.json -> ok=true
- authenticated=true

## Fail-closed rule
If smoke test fails, system stays in NO_TRADE and raises a critical alert.

## Next (implementation)
- Contract mapping (symbol -> conid) using iserver/secdef/search
- Paper order routing (still gated by EQS/entropy/overfit)
