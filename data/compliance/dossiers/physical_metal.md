# Sharia authority dossier — physical_metal
Prepared 2026-08-30 under correction 3 (addendum 138): a T1-phase deliverable so approval day is go day.

**Class:** allocated physical precious-metal funds

## R-CL-21's three conditions

**1 · Fully funded.** Every order in this class is cash spot, long-only, no margin, no leverage — enforced in code by the book-level netting gate (T-R9: net short refused, cost beyond cash refused) and the mandate gates upstream.

**2 · Deliverable / compliant form.** each fund holds allocated, audited physical metal 1:1 (AAOIFI Standard No. 57 posture); shares are spot, fully funded

**3 · Named contracts awaiting sign-off.** The exact instruments, each with its screening basis from the append-only register:

- `XAUUSD.FOREX` — screening basis on the register under its class rule
- `XAGUSD.FOREX` — screening basis on the register under its class rule
- `XPTUSD.FOREX` — screening basis on the register under its class rule
- `XPDUSD.FOREX` — screening basis on the register under its class rule
- `GLD.US` — screening basis on the register under its class rule
- `SLV.US` — screening basis on the register under its class rule
- `PPLT.US` — abrdn Physical Platinum — allocated physical backing; AAOIFI Standard No. 57 posture (spot metal, no leverage)
- `PALL.US` — abrdn Physical Palladium — allocated physical backing; same standard posture
- `PHYS.US` — Sprott Physical Gold Trust — fully allocated, audited physical gold; AAOIFI No.57 posture
- `CEF.US` — Sprott Physical Gold and Silver Trust — allocated physical basket

## Standing gaps, stated
- The equity ratio screens are certified-index-deferred until the fundamentals feed exists (addendum 135).
- No order in any class can execute until the authority's sign-off record is written; the gate is code (`testing/t2_live_gate.require_authority`), not procedure.