PROPERTY OF UKAML LTD - CONFIDENTIAL - DO NOT COPY - DO NOT UPLOAD TO EXTERNAL AI - v2.6

# IBKR endpoints mapping (Client Portal Gateway)
These endpoints vary by gateway version and permissions. This file is where the tech maps the exact working endpoints.

Minimum required for LIVE reconciliation:
- Auth / session health:
  - /v1/api/tickle
  - /v1/api/iserver/auth/status
  - /v1/api/iserver/heartbeat

- Positions:
  - portfolio positions endpoint (gateway-dependent)

- Orders:
  - open orders endpoint (gateway-dependent)

- Executions/Fills:
  - trades/executions endpoint (gateway-dependent)

Implementation requirement:
- All must return normalized schema for reconcile loop:
  account: equity/cash/currency
  positions: symbol/qty/avg_price
  orders: order_id/symbol/side/qty/type/status
  fills: fill_id/order_id/symbol/qty/price/ts
