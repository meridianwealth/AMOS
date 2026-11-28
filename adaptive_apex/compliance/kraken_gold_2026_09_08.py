"""Gold-token screen under AAOIFI Shari'ah Standard No. 57 — operator
ruled 2026-09-08 (addendum 218): screen PAXG and XAUT under the
standard's physical-gold terms; the screen decides the admission.

THE STANDARD'S CONDITIONS (R1 — primary source: AAOIFI No. 57, 2016,
developed with the World Gold Council), as applied to a token:

1. FULL BACKING BY ALLOCATED PHYSICAL GOLD — not a claim on a pool,
   but identified, serial-numbered bars.
2. CONSTRUCTIVE POSSESSION (qabd hukmi) — documented, transferable
   ownership of the allocated gold passing with the token.
3. SPOT SETTLEMENT — exchange of countervalues in the same session; a
   venue spot trade settles instantly, which §8 already requires.

THE EVIDENCE PER TOKEN (grade B — issuer documentation plus
independent third-party attestation reports; NOT a Sharia board
certification of these specific tokens, and labelled so):

* PAXG (Paxos Gold): each token is one fine troy ounce of an
  LBMA Good Delivery bar, ALLOCATED (specific serial-numbered bars),
  custodied in LBMA vaults; MONTHLY attestation by KPMG LLP (prior:
  WithumSmith+Brown) that allocated gold matches token supply;
  redeemable for physical bars (min 430 PAXG = one full bar), or
  unallocated Loco London / USD for institutions. Issuer regulated by
  NYDFS. Sources: paxos.com/pax-gold and the PAXG terms; attestation
  reports public.
* XAUT (Tether Gold): each token assigned to a specific bar number on
  a London Good Delivery bar, fully ALLOCATED, vaulted in Switzerland
  (TG Commodities); per-bar allocation checkable by wallet address;
  QUARTERLY attestation by BDO Italia; physically redeemable
  (~430 XAUT = one full bar, 25bps fee). Sources: Tether Gold reports
  and attestation documents.

VERDICT: both satisfy the three conditions on documented structure —
allocated bars, documented per-bar ownership moving with the token,
spot settlement at the venue. KNOWN GAPS, stated: XAUT's attestation
cadence is quarterly not monthly and its custody is single-issuer
outside the LBMA bank network; neither token carries a formal board
certification. The admission therefore rides the normal board-PASS
review-queue row (operator veto lane), and the gaps live in this
header, auditable.
"""

#: (symbol, category, rank) — rank 999: not a market-cap fill decision.
GOLD_2026_09_08 = (
    ("PAXG", "GOLD_ALLOCATED", 999),
    ("XAUT", "GOLD_ALLOCATED", 999),
)
