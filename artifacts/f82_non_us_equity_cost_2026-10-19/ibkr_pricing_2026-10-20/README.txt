IBKR stock commission pages, the primary read behind R-CL282-1 (CL-282, F82),
RATIFIED by Hussain in ledger addendum 821.

Fetched 2026-10-20T09:17Z by session adaptive-apex-oneclick-prod-e0:
  curl -sL -A "<Chrome 129 desktop User-Agent>" \
    https://www.interactivebrokers.com/en/pricing/commissions-stocks-europe.php
  curl -sL -A "<Chrome 129 desktop User-Agent>" \
    https://www.interactivebrokers.com/en/pricing/commissions-stocks-asia-pacific.php
HTTP 200, rendered on the server; no login, no orders endpoint. Each page
carries every region's tables. The *.tables.txt files are the same HTML
parsed row by row (each <tr> one ROW line, its cells joined by " | ").

Read: the Tiered column at the lowest volume tier, for the twelve exchanges of
adaptive_apex/execution/cost_registry.py NON_US_EQUITY_TIERED. Every rate and
minimum matched the registry. The fixed tiered per-order maximums (EUR 29.00 for
Amsterdam, Paris and Xetra; CHF 49.00 for Switzerland) are not carried; this is a
stated gap in the over-charging direction.

The hashes in SHA256SUMS.txt are of the bytes as fetched, with LF line endings,
which is how git stores them. With core.autocrlf=true a checkout may write CRLF,
so verify against the stored blob:
  git show HEAD:<path> | sha256sum
