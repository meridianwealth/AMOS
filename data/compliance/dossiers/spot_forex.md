# Sharia authority dossier — spot_forex
Prepared 2026-09-17 under correction 3 (addendum 138): a T1-phase deliverable so approval day is go day.

**Class:** currency pairs, cash spot (bay al-sarf), long-only per leg, fully funded — spot PRICE strategies only; any strategy monetising the interest differential (carry / rollover) fails by construction (addendum 137, USDZAR clause generalised to every pair)

## R-CL-21's three conditions

**1 · Fully funded.** Every order in this class is cash spot, long-only, no margin, no leverage — enforced in code by the book-level netting gate (T-R9: net short refused, cost beyond cash refused) and the mandate gates upstream.

**2 · Deliverable / compliant form.** bay al-sarf conditions, BINDING in every pair's basis (addendum 137): spot form with immediate settlement (T+2 customary is the venue's spot convention — IBKR's own spot-currencies page, read 2026-09-17: 'Settlement typically occurs within two business days'), no leverage, no rollover interest, swap-free. VENUE CONTRACT REVIEW at IBKR, for the authority to confirm before the class is signed: (a) the spot venue is IDEALPRO; orders below its minimum size route through IBKR's automatic currency conversion at +/-0.03% on the rate with no separate commission (IBKR commissions page, read 2026-09-17) — a GBP100 probe is a conversion trade, not an IDEALPRO print, and its cost measurement must say so; (b) a fully funded leg never leaves a NEGATIVE currency balance, so no debit interest can arise — enforced by the T-R9 net-book gate, which is coded (testing/t2_live_gate.net_book_check) and, as of 2026-09-17, NOT yet called on the live order path — a named gap this dossier does not paper over; (c) IBKR PAYS credit interest on currency cash balances above its threshold — the compliant form requires that credit interest be declined in the account settings or purified, an OPERATOR act to confirm at sign-off; (d) IBKR FX CFDs are a leveraged, cash-settled product and are EXCLUDED from this class entirely

**3 · Named contracts awaiting sign-off.** The exact instruments, each with its screening basis from the append-only register:

- `EURUSD.FOREX` — PASS — operator ratification 2026-08-30 (ledger addendum 137): spot currency exchange (bay al-sarf) PASSES with binding conditions — swap-free, no leverage, no rollove
- `GBPUSD.FOREX` — PASS — operator ratification 2026-08-30 (ledger addendum 137): spot currency exchange (bay al-sarf) PASSES with binding conditions — swap-free, no leverage, no rollove
- `USDJPY.FOREX` — PASS — operator ratification 2026-08-30 (ledger addendum 137): spot currency exchange (bay al-sarf) PASSES with binding conditions — swap-free, no leverage, no rollove
- `USDCHF.FOREX` — PASS — operator ratification 2026-08-30 (ledger addendum 137): spot currency exchange (bay al-sarf) PASSES with binding conditions — swap-free, no leverage, no rollove
- `AUDUSD.FOREX` — PASS — operator ratification 2026-08-30 (ledger addendum 137): spot currency exchange (bay al-sarf) PASSES with binding conditions — swap-free, no leverage, no rollove
- `NZDUSD.FOREX` — PASS — operator ratification 2026-08-30 (ledger addendum 137): spot currency exchange (bay al-sarf) PASSES with binding conditions — swap-free, no leverage, no rollove
- `USDCAD.FOREX` — PASS — operator ratification 2026-08-30 (ledger addendum 137): spot currency exchange (bay al-sarf) PASSES with binding conditions — swap-free, no leverage, no rollove
- `EURGBP.FOREX` — PASS — operator ratification 2026-08-30 (ledger addendum 137): spot currency exchange (bay al-sarf) PASSES with binding conditions — swap-free, no leverage, no rollove
- `USDSGD.FOREX` — PASS — operator ratification 2026-08-30 (ledger addendum 137): spot currency exchange (bay al-sarf) PASSES with binding conditions — swap-free, no leverage, no rollove
- `USDZAR.FOREX` — PASS — operator ratification 2026-08-30 (ledger addendum 137): spot currency exchange (bay al-sarf) PASSES with binding conditions — swap-free, no leverage, no rollove
- `EURJPY.FOREX` — NO per-pair register row — class rule only (hand file); a per-pair row is owed before this pair's first order
- `GBPJPY.FOREX` — NO per-pair register row — class rule only (hand file); a per-pair row is owed before this pair's first order
- `EURCHF.FOREX` — NO per-pair register row — class rule only (hand file); a per-pair row is owed before this pair's first order
- `AUDJPY.FOREX` — NO per-pair register row — class rule only (hand file); a per-pair row is owed before this pair's first order
- `CADJPY.FOREX` — NO per-pair register row — class rule only (hand file); a per-pair row is owed before this pair's first order
- `CHFJPY.FOREX` — NO per-pair register row — class rule only (hand file); a per-pair row is owed before this pair's first order
- `EURAUD.FOREX` — NO per-pair register row — class rule only (hand file); a per-pair row is owed before this pair's first order
- `EURCAD.FOREX` — NO per-pair register row — class rule only (hand file); a per-pair row is owed before this pair's first order
- `EURNZD.FOREX` — NO per-pair register row — class rule only (hand file); a per-pair row is owed before this pair's first order
- `GBPAUD.FOREX` — NO per-pair register row — class rule only (hand file); a per-pair row is owed before this pair's first order
- `GBPCAD.FOREX` — NO per-pair register row — class rule only (hand file); a per-pair row is owed before this pair's first order
- `GBPCHF.FOREX` — NO per-pair register row — class rule only (hand file); a per-pair row is owed before this pair's first order
- `AUDCAD.FOREX` — NO per-pair register row — class rule only (hand file); a per-pair row is owed before this pair's first order
- `AUDNZD.FOREX` — NO per-pair register row — class rule only (hand file); a per-pair row is owed before this pair's first order
- `NZDJPY.FOREX` — NO per-pair register row — class rule only (hand file); a per-pair row is owed before this pair's first order
- `USDSEK.FOREX` — NO per-pair register row — class rule only (hand file); a per-pair row is owed before this pair's first order
- `USDNOK.FOREX` — NO per-pair register row — class rule only (hand file); a per-pair row is owed before this pair's first order
- `USDMXN.FOREX` — NO per-pair register row — class rule only (hand file); a per-pair row is owed before this pair's first order
- `AUDCHF.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `AUDMXN.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `AUDNOK.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `AUDSEK.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `AUDSGD.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `AUDZAR.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `CADCHF.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `CADMXN.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `CADNOK.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `CADNZD.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `CADSEK.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `CADSGD.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `CADZAR.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `CHFMXN.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `CHFNOK.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `CHFNZD.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `CHFSEK.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `CHFSGD.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `CHFZAR.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `EUREUR.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `EURMXN.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `EURNOK.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `EURSEK.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `EURSGD.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `EURZAR.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `GBPGBP.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `GBPMXN.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `GBPNOK.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `GBPNZD.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `GBPSEK.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `GBPSGD.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `GBPZAR.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `JPYMXN.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `JPYNOK.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `JPYSEK.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `JPYSGD.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `JPYZAR.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `MXNSGD.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `MXNZAR.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `NOKNZD.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `NOKSEK.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `NOKSGD.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `NOKZAR.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `NZDMXN.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `NZDSEK.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `NZDSGD.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `NZDZAR.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `SEKSGD.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `SEKZAR.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `SGDZAR.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o
- `USDUSD.FOREX` — NO per-pair register row — admitted by catalogue discovery 231 under delegated admission 229; ruled currency set (snapshot 2026-09-09); spot price strategies o

## Standing gaps, stated
- The equity ratio screens are certified-index-deferred until the fundamentals feed exists (addendum 135).
- No order in any class can execute until the authority's sign-off record is written; the gate is code (`testing/t2_live_gate.require_authority`), not procedure.