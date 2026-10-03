"""Alerts and notifications — the estate's one DELIVERY layer (CL-89, addendum 536).

The estate writes every signal an alert needs — RED receipts keyed on the defect,
work orders with fix classes, the kill switch, the daemon table, the fix-class-I
task list, the nightly verdict — and before this package sent none of it anywhere.

This package decides DELIVERY only: tier, channel, repeat, acknowledgement, mute.
It re-derives nothing the health estate already settled — the health estate's
dedup-on-defect, its AMBER persistence and the watcher's once-a-day alarm guard
are the half that was already built. Nothing here grades, scores or files a
finding; what it reads it reads from each record's own file.

Modules, in build order (CL-89's components):

  outbox    (1) the append-only outbox ledger — the record first, the send second
  rules     (2) the four tiers from the source records, no new statistics
  queue     (3) dedup on the source key, repeats, quiet hours, mutes, the rate
  telegram  (4) the Bot API adapter and the READ-ONLY two-way commands
  content   (6) what may never be sent: a credential, a withheld figure, the
                word G1-CERT gates; the body dated by the data's day

Component (5), WhatsApp, is RETIRED by ruling (Hussain, 2026-10-03: "lets just
keep it to telegram"). Component (7) is `scripts/loop_alerts.py` under the daemon
manager and the watcher's dead-man's hook. Component (8), the plants, is
`scripts/mc_alerts.py`.

Rulings carried (all RESOLVED 2026-10-03, ledger notes under addendum 536):
Telegram only; quiet hours 23:00-08:00 with the digest at 08:00; a money-path RED
order is P1; forward fills go to the digest, a T2 verdict is P1, a stuck entry is
P0; a P0 repeats every 30 minutes until acknowledged and escalates at 60 minutes
to a Telegram repeat with sound.
"""
