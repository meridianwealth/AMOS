# R-ALERTS — Alerts and notifications for AMOS: what we need, and Telegram against WhatsApp

*Research, 2026-10-03, for Hussain ("do an extensive research on the best way to produce relevant alerts and
notifications ... preferably look into giving alerts and notifications via whatsapp or telegram"). Grades: A
primary (official documentation, the SRE book), B practitioner (Ewaschuk, PagerDuty guides), C blog. Nothing
here is built; the estate has no notifier of any kind today (inventory: `notify`, `telegram`, `whatsapp`,
`email`, `pushover` all return no module; `alert` returns only data freshness and the response taxonomy).*

## 1. What the estate already produces that an alert could carry

Everything below exists and is written nightly or continuously; none of it leaves the machine.

| Source (owner) | What it holds | Severity vocabulary it already uses |
|---|---|---|
| `data/health/findings.jsonl`, `work_orders.jsonl` (`health/receipt_findings.py`) | a RED receipt files a finding and a work order at once, an AMBER after persistence; ids keyed on the DEFECT so a standing RED is one order however many nights it fires | RED / AMBER / ERROR; work-order `severity` (numeric), `money_path` flag, runbook `fix_class` I / D / R / C / G |
| `data/health/full_assurance_report.txt` (`health/full_assurance.py`) | the nightly words-on-top verdict per lens (failing / watch / not graded), `GRADED FROM:`, `MECHANICAL FINDINGS:` | failing / watch / not graded — no overall number exists, by ruling |
| `data/health/watcher_heartbeat.json`, `watcher_state.json` (`health/watcher.py`) | the continuous watcher's heartbeat, `alarms_this_cycle`, `WATCH.funnel_creation`, per-(instrument, day) AMBER with a once-a-day `already_alarmed` guard | AMBER / RED |
| the `tasks` key (`reporting/owner_tasks.py`, `l_emitter.py`) | what waits on HUSSAIN: open work orders whose newest closure row is fix class **I** (input from Hussain) and unsigned CR drafts | by construction his list |
| `data/kill_switch.json` (`testing/risk_switches.py`) | Tier 1 operational trip (parity defect, spec-hash mismatch, data-feed loss, netting violation, venue reject storm), Tier 2 graduated multiplier, Tier 3 circuit breaker pending operator review | halt_all / multiplier / human re-entry |
| `scripts/daemon_manager.py status` | each of six daemons RUNNING / not, pid, commit, stale-source flag | running / stopped / stale |
| `data/runs/runs.jsonl`, `runtime/command_executor.py` | a signed run-room command's lifecycle to VERIFIED | verified / pending / failed |
| the forward book (`testing/t1_paper.py`, `t2_live_gate.py`, `runtime/live_lifecycle.py`) | entries, exits, fills, a position stuck in ENTRY_SUBMITTED (CL-63), T2 containment verdicts | states |
| `data/vendors` freshness (`data_vendors/freshness.py`, R-TB-4) | is the newest bar the newest bar there should be | stale / fresh |
| the ledger and the fault log | a new addendum; a new CL row; a ruling raised | — |

The runbook's own goal line (v10 master): "I, D, R resolvable from the page; C and G are the <= 20%". The
page is the run room. An alert is the run room's reach when nobody is looking at it.

## 2. The alerting literature, read for a one-operator estate

**Google SRE, "Monitoring Distributed Systems" (Ewaschuk, ed. Beyer) — A.** Alerts are "classified as tickets,
email alerts, and pages". The questions before any page: "Does this rule detect an otherwise undetected
condition that is urgent, actionable, and actively or imminently user-visible?"; "Will I ever be able to ignore
this alert, knowing it's benign?"; "Can I take action in response to this alert? Is that action urgent?"; "Are
other people getting paged for this issue?". Capacity: "I can only react with a sense of urgency a few times a
day before I become fatigued." Symptoms, not causes: alert on "what's broken", carry "why" in the body.
Simplicity: "the rules that catch real incidents most often should be as simple, predictable, and reliable as
possible"; a signal collected but never used in an alert or a dashboard is a "candidate for removal".

**Ewaschuk, "My Philosophy on Alerting" — B (the SRE chapter's source).** "Pages should be urgent, important,
actionable, and real. They should represent either ongoing or imminently critical problems." "Err on the side
of removing noisy alerts — over-monitoring is a harder problem to solve than under-monitoring." "Alerts that are
less than 50% accurate are broken; even those that are false positives 10% of the time merit more
consideration." Sub-critical alerts go to "ticket systems, daily reports, or email workflows — but always with
accountability mechanisms to prevent alerts from being systematically ignored." Every page carries a playbook
that "briefly explain[s] alert meanings and current context".

**PagerDuty practice — B.** Deduplicate on a key that names the CONDITION ("a dedup_key value in the trigger
event's body ... subsequent alerts with a matching dedup_key deduplicate into the same incident"); group related
alerts into one incident; suppress what is "pure noise and non-actionable"; map every alert to an owner and a
written escalation path; P0 means "user-facing impact is active and significant".

**What transfers.** The estate's health estate already does the hard half — RED files once per defect, AMBER
needs persistence, ids are keyed on the condition, the watcher alarms once a day per key. An alert layer must
NOT re-derive any of that; it reads the records those modules write and decides only delivery: to whom, how
loud, how often, with what follow-up. The one operator is Hussain; "are other people getting paged" has a
different meaning here — it is "is Claude Code's session already acting on this", which the closure chain's
`acts_pending` answers.

## 3. The two channels, from their own documentation

### Telegram Bot API — A (core.telegram.org)
- Delivery: HTTPS `sendMessage` with a bot token and a `chat_id`; "1-4096 characters after entities parsing";
  `parse_mode` MarkdownV2 or HTML; `disable_notification` (a silent message) and `protect_content`.
- Two-way: `InlineKeyboardMarkup` buttons with `callback_data` of "1-64 bytes" — enough for `ack:<order_id>`,
  `mute:<key>:24h`, `open:<url>`; commands (`/status`, `/tasks`, `/mute`) arrive as updates.
- Updates: webhook (HTTPS on "443, 80, 88, 8443") OR long polling via `getUpdates` — "it's not possible to get
  updates via long polling while an outgoing Webhook is set". Long polling needs no inbound port, which suits a
  machine behind a home router.
- Limits (Bots FAQ): "In a single chat, avoid sending more than one message per second"; "In a group, bots are
  not be able to send more than 20 messages per minute"; bulk "about 30 messages per second"; a 429 carries
  `retry_after`.
- Reach: a bot cannot start a conversation — the operator presses Start once; after that the bot may message at
  any time, with no template, no window, no category and no charge.
- Cost: none. Privacy: the bot token is a credential (never logged — the estate's standing rule); the chat is
  end-to-end encrypted only in secret chats, which bots cannot use, so message content is readable by Telegram.
- Failure modes: Telegram outage (rare, external); token leak (rotate via BotFather); a muted phone.

### WhatsApp Business Platform (Cloud API) — A (developers.facebook.com)
- Reach: "Template messages are the only type of message that can be sent to WhatsApp users outside of a
  customer service window"; the window is 24 hours from the user's last message. Every business-initiated
  alert is therefore a pre-approved TEMPLATE ("Templates are automatically reviewed upon creation or after
  editing ... if rejected ... it cannot be sent"), in one of three categories (marketing, utility,
  authentication); an operational alert is a UTILITY template with placeholders.
- Opt-in: "Before messaging people on WhatsApp, businesses are required to obtain opt-in permission"; the
  business must "provide clear instructions for how people can opt out ... and honor these requests".
- Cost: "Effective July 1, 2025, Meta charges on a per-message basis"; utility templates are free only inside
  an open window; US rates on the order of $0.004 per utility message (practitioner summaries, C); from
  1 October 2026 service messages are also billed with 1,000 free a month per number (C).
- Limits: business-initiated messaging tiers 250 → 2,000 → 10,000 → 100,000 unique recipients per rolling 24
  hours, raised by business verification or by delivered volume at high quality; a template "Paused ... due to
  recurring negative feedback".
- Infrastructure: a Meta Business account, a WhatsApp Business account, a phone number not already on WhatsApp,
  a Meta app with the WhatsApp product, a permanent system-user token, and a PUBLIC HTTPS webhook for
  inbound (replies, delivery status) — or a provider (Twilio and others) in front of it.
- Failure modes: template rejection or pause; quality-rating downgrade; a webhook the home machine cannot
  host; account review.

### Alternatives considered (B/C)
ntfy (self-hostable push, priorities, action buttons, free; no acknowledgement tracking), Pushover (one-time
purchase, five priorities, dependable), Signal (unofficial CLI only). Any of them fits a one-operator estate;
none is Hussain's daily messenger, which is the point of the ask.

## 4. Recommendation on the channel

**Telegram as the primary channel; WhatsApp only as an optional second, and only for the one-line page.**
Telegram costs nothing, needs no public endpoint (long polling), carries 4,096 characters with formatting, has
two-way buttons for acknowledge/mute, and can speak at any hour without a template. WhatsApp requires a
business account, an approved template per alert shape, an opt-in record, a public HTTPS webhook for any reply,
per-message billing, and a quality rating that can pause the template under the estate's own operator — all for
a channel that then carries the same words. If WhatsApp is wanted because it is the phone's loudest
notification, use it for ONE utility template — "AMOS P0: {fault}. Open the run room." — sent only for Tier-1
kill-switch trips and daemon death, and let Telegram carry everything else.

## 5. What we would need: the alert taxonomy for AMOS

Severity is decided by what the operator must DO and how soon, never by which checker fired. Every alert names
its source record, its dedup key and its playbook line.

| Tier | Meaning | Sources | Delivery |
|---|---|---|---|
| **P0 PAGE** — act now | the book is at risk or the machine computing it has stopped: Tier-1 kill-switch trip; Tier-3 circuit breaker awaiting human re-entry; a live position in ENTRY_SUBMITTED past its timeout (CL-63); a daemon not RUNNING after the ensure's cycle; venue link down with an open position (CL-73); data-feed loss on a traded instrument | Telegram with sound, repeat every 30 minutes until acknowledged, escalate to the WhatsApp template at 60 minutes if enabled; never muted |
| **P1 ATTEND** — today | a RED receipt that filed a work order on the money path; a new fix-class-I task (input from Hussain); a T2 containment verdict; a cost-drift DRIFT line; a stale cached series on a traded instrument; a new ruling raised in the ledger | Telegram with sound, once, with ack/mute buttons; unacknowledged at 24 hours → repeat once |
| **P2 DIGEST** — read when convenient | the nightly words-on-top verdict per lens; funnel and learner lines; work orders opened/closed; new addenda; cell counts | one silent Telegram message a day at a fixed hour, 4,096-character budget, link to the run room |
| **P3 RECORD** — never sent | everything else the health estate writes | stays in the ledgers; the digest says how many |

The Ewaschuk test applied to each P0: urgent (yes, by definition of the tier), important (the book or the
machine), actionable (re-enter, restart, review), real (a kill-switch trip is a fact, not a threshold). P1 is
the ticket class with the accountability Ewaschuk demands: the ack is recorded; an unacknowledged P1 is itself
a P2 line the next day. Nothing from a GREEN run is ever sent, and no per-component green share is sent (the
ruling: no overall number exists).

## 6. What we would need: the mechanics

1. **An outbox ledger**, append-only, `data/alerts/outbox.jsonl`: one row per alert — tier, dedup key, source
   record id, body hash, channel, send time, delivery result, ack time, muted-until. The record first, the send
   second; a send that fails is a row that says so.
2. **Dedup and grouping** by the source's own key (the finding id, the order id, the daemon name, the fault
   name): one open alert per key; a repeat becomes a count on the existing row, not a new message; P0 repeats
   are the only re-sends, on a stated schedule.
3. **Rate limits** honoured by construction: a queue that sends at most one message a second per chat and
   obeys `retry_after` on a 429; the digest batches.
4. **Quiet hours** apply to P1 and P2 only; a P0 ignores them. Mute is per key, time-boxed (24 h / 7 d), by
   button or `/mute`, written to the outbox; a muted key's repeats are counted silently.
5. **Two-way**: `/status` (daemon table and heartbeat age), `/tasks` (the fix-class-I list), `/ack <id>`,
   `/mute <key> <hours>`, `/digest now`; inline buttons on every P0/P1 for ack and mute. Replies are read by
   long polling from a small daemon under `daemon_manager` (so the ensure restarts it), never by a webhook on
   the home machine.
6. **Content rules**: body = tier, one-line symptom, the source id, the playbook line (the runbook entry's
   `symptom`/`likely_cause`/`fix_class`), a deep link to the run room page. Never a credential, never an
   account id, never a figure the metric gate withholds (R-A1 unreliable series render as the em-dash), never
   the word "compliant" (G1-CERT governs claims that leave engineering). The chat is Hussain's own phone, so
   positions and P&L may appear; the content rule is about what the estate asserts, not about secrecy.
7. **Credentials**: bot token and chat id in `.env` (`TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`), read once,
   never logged (the standing rule); the WhatsApp system-user token likewise if that channel is enabled.
8. **Self-monitoring**: the notifier's own heartbeat is a daemon the watcher watches; a notifier that cannot
   reach Telegram for 30 minutes writes a RED receipt (which the health estate files) and, if WhatsApp is
   enabled, tries the P0 template once. The watcher's `already_alarmed` guard is the pattern.
9. **A daily proof the pipe works**: the digest IS the proof — a day without a digest is a P0 condition the
   watcher raises (the "dead man's switch" the race research named, CL-64's list).

## 7. Break tests before any of this is trusted (the plants)

- **Storm**: 500 RED receipts on one defect in one night → exactly one P1 message, one outbox row with count
  500. - **GREEN**: a fully green run → zero messages, one digest. - **Mute**: a muted key's repeat → no
  message, a count; a P0 under mute → sent anyway. - **Rate**: 50 alerts in one second → delivered in order
  over ≥ 50 seconds, no 429 surfaced. - **Dead pipe**: Telegram unreachable → outbox rows marked failed, a RED
  receipt filed, the WhatsApp fallback fired once. - **Leak**: a body containing the token or an account id →
  refused before send (a structural check, as the finder's causal check). - **Clock**: a digest dated by the
  machine's wall clock when the data's newest day is older → the digest names the data's day (CL-72's rule).
- **Accuracy**: Ewaschuk's bar — after a month, the share of P0/P1 alerts the operator acted on; under 50% is
  broken, under 90% is a redesign of that rule.

## 8. What this does NOT decide (rulings)

(a) Whether WhatsApp is enabled at all (a Meta business account and a template are Hussain's to open);
(b) quiet hours and the digest hour; (c) which health lenses' REDs are P1 and which stay P2 (the money-path
flag is the proposed line); (d) whether the forward book's every fill is P1 or digest; (e) the P0 repeat
interval (30 minutes proposed, a priori) and the escalation hour.

## Sources
A: Google SRE, Monitoring Distributed Systems (sre.google/sre-book/monitoring-distributed-systems); Telegram
Bot API reference and Bots FAQ (core.telegram.org/bots/api, /bots/faq); WhatsApp Business Platform: pricing,
message templates, messaging limits, getting opt-in (developers.facebook.com/docs/whatsapp/...). B: Ewaschuk,
My Philosophy on Alerting; PagerDuty, How to Reduce Noise / Alerts / Event Management. C: 2026 pricing
summaries (unipile, engagelab, setsmart); ntfy/Pushover/Telegram comparisons (pingwire, bigiron).
