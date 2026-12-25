# R-F285 — the alert queue's incident lifecycle (F285-ALERT-INCIDENT-LIFECYCLE)

**Four-step: step 4 of 4 — results in section 7**

Session A7, worktree wt-A7, 2026-12-25. Rows CL-1224, CL-1225, CL-1226, CL-1280, CL-1356
(vault `05-build/open-items.md`). Only CL-1224 carries a ruling cell (**YES**: "whether a standing
P1 re-escalates by age, by impact or by missing owner response, at what cadence, and whether the
digest names standing incidents with their age, is Hussain's call"). It is researched here by the
four steps and built PROVISIONAL (Hussain, ledger 0766b79b; re-stated 2026-12-18). The other four
rows carry `no` and are built outright under the drill.

Measured on the LIVE outbox `C:/dev/AdaptiveApex/Adaptive_Apex_OneClick_Prod/data/alerts/outbox.jsonl`
(3,600 rows, 2026-10-03T12:50Z to 2026-12-25T00:53Z, 0 torn), read-only, folded with this tree's
`adaptive_apex.alerts.outbox.fold` at 8005ed96: `research/data/R-F285/measure_outbox.py` and its
output `research/data/R-F285/measure_outbox.out`.

## 1. The options for CL-1224 (a standing, unacknowledged P1)

| | Option |
|---|---|
| O1 | Status quo (addendum 550, ratified 2026-10-03): sent once, repeated ONCE after 24 h if unacknowledged, then `hold` on every poll while it stands; the digest prints the P0/P1 count only |
| O2 | O1, plus a daily STANDING list: each standing P1 named with its original age, days since last sent and sends |
| O3 | Re-send every 24 h while unacknowledged |
| O4 | Re-send on a doubling interval from the first send (24 h, 48 h, 96 h, then every 7 d) |
| O5 | O1, plus a weekly roll-up message listing every standing P1 |

## 2. Step 1 — break every option alone, on our stores

Replay of every P1 key's life on the live outbox, `research/data/R-F285/break_options.py`
(output `research/data/R-F285/break_options.out`), now = 1798160444 (2026-12-25T01:00:44Z).
A key's life runs from its first `sent` row to its first `resolved` or `ack` row, else to now.
Quiet hours and the flood budget are not modelled in this leg (the gate models them).
760 P1 keys had a first send over 82.4 days: **9.22 first sends a day** is the phone's P1 traffic
today (derived from data).

| Option | Re-sends added (82.4 d) | Per day mean / p95 / max | Last 14 d mean | Longest silence of a standing P1 | Break |
|---|---|---|---|---|---|
| O1 | 131 (the one repeat) | 1.56 / 8 / 35 | 3.36 | **55.7 d** | the defect itself: 73 P1 stand now, median age 13.4 d; 44 of 77 open keys silent > 7 d; `WO-2026-09-16-BT-G04` and `input:WO-2026-09-09-0003` open 82.5 d, last sent 42.5 d ago |
| O2 | 0 sends; 1 message a day | — | — | 1 d (in the list) | 73 standing names at ~90 characters is ~6,600 characters, past Telegram's 4,096 (`content.MAX_LEN`); the digest is already cut at that limit with a mark, so the list cannot ride in the digest and must be its own message, ordered, with the remainder counted rather than dropped |
| O3 | 1,843 | 21.94 / 48 / 58 | **42.79** | 1.0 d | 4.6x the phone's whole P1 traffic in the last 14 days; most standing keys are not owner-actionable (`clear_refused:*` ×4 open 35.6 d, `t2:*:VOID`), so the repetition is of noise: the alarm-flood case the release budget (`queue.RELEASE_MAX`) exists for |
| O4 | 424 | 5.05 / 23 / 36 | 8.93 | 7.0 d | roughly DOUBLES the phone's P1 traffic (8.93 added against 9.22 first sends a day); p95 23 a day on bad days; each re-send sounds (`silent=False`), so the noise keys above ring weekly forever |
| O5 | 0 sends; 1 message a week | — | — | 7 d | an incident that began the day after a roll-up is unseen for up to 7 d after its one repeat (day 2 to day 8), which is CL-1224's own failure shortened, not removed; same 4,096 limit as O2 |

Breaks carried from the record: addendum 550 ratified O1's tier design (P1 once, one repeat), so
any other option re-opens a settled ruling (break-test item 6): that is why this row is Hussain's
and why the build is PROVISIONAL. The release flood budget (`RELEASE_MAX` 9 in `RELEASE_WINDOW_S`
600 s, `queue.py`, IEC 62682 / EEMUA 191 as tabulated by IChemE 2021) bounds any option that
sends.

## 3. Step 2 — research at each break, graded, quoted from full text

Fetched and read in full on 2026-12-25 by a research leg on this one question (it informs, never
decides). Grades: A peer-reviewed and replicated · B practitioner-measured, self-published by
someone selling something (named) · C marketing or anecdote · E worth pre-registering.

| # | Source (full text read) | Grade | Verbatim | Scope | Bears on |
|---|---|---|---|---|---|
| S1 | Wang, Yang, Chen & Shah, "An overview of industrial alarm systems", IEEE T-ASE 13(2), 2016, ece.ualberta.ca copy — https://www.ece.ualberta.ca/~tchen/papers/WangJD_YangF_TASE_2016April.pdf | A (review) | p.1056: "chattering and stale alarms are the alarms whose time durations are very short (e.g., less than 20 s) [106] or exceptionally long (e.g., more than 24 hours)"; p.1048: "When the alarm rate is too high, operators have no choice but to ignore many of the occurred alarms." | control room; the 24 h is SECOND-HAND (EEMUA 191, ISA-18.2, not read) and is a nuisance-DETECTION threshold, not a re-notify interval | against O3/O4: a long-standing alarm is a design defect, remedied by redesign and shelving |
| S2 | Siemens Industry, "Setting a new standard in alarm management: how to follow the ISA 18.2 standard", PAWP-00020-0110, 2010 — https://support.industry.siemens.com/cs/attachments/109772836/WP_Alarm_Management_ISA_18.pdf | B (sells PCS 7 DCS alarm management) | p.14: "identify stale alarms, which are those alarms that remain in the alarm state for an extended period of time (> 24 hours)"; p.14: "The system should allow the alarm display to be filtered, based on time in alarm, in order to create a stale alarm list."; p.11: "Alarms that are shelved will reappear after a preset time period so that they are not forgotten."; p.11: "Systems that support shelving must provide a display which lists all shelved alarms." | DCS console | FOR O2/O5 (a stale list by time in alarm); AGAINST O1 ("so that they are not forgotten"); no interval |
| S3 | IChemE Safety Centre, "Lead Process Safety Metrics: Alarm Rationalisation", LC 0151_21, 2021 — https://www.icheme.org/media/17392/lc-0151_21-lead-process-safety-metrics-alarm-rationalisation-final.pdf | B (professional body selling training and guidance) | Table 1: "Alarm that remains annunciated for an extended period of time (eg 24 hours)."; Table 2: "No. of stale alarms" "<5*" (IEC/ISA) "<10^" (EEMUA), action "Bad actor resolution of stale alarm list." | plant KPIs reviewed by engineering | FOR a stale list that is acted on; the remedy is resolving the cause, not reminding |
| S4 | Michels, Gilbert, Koval & Wekenborg, "Alarm fatigue in healthcare: a scoping review", BMC Nursing 24:664, 2025 — https://www.ebi.ac.uk/europepmc/webservices/rest/PMC12181921/fullTextXML | A (consensus definition across studies) | "repeated exposure to frequent or non-actionable alarms leads to sensory overload, emotional strain"; "there is general consensus that Alarm Fatigue represents a form of alarm desensitization" | clinicians, many alarms an hour | AGAINST repeating non-actionable alerts; silent on a true owner-only alert |
| S5 | Bonafide et al., J Hosp Med 2015;10(6):345-51, PMC4456276 — https://pmc.ncbi.nlm.nih.gov/articles/PMC4456276/ | E (one observational study) | "incremental increases in response time as the number of non-actionable alarms in the preceding 120 minutes" | bedside nurses | repetition slows response — CONTRADICTED by S6 |
| S6 | Bonafide et al., "Video analysis of factors associated with response time to physiologic monitor alarms", PMC5459660 — https://pmc.ncbi.nlm.nih.gov/articles/PMC5459660/ | E | prior exposure "was not associated with response time"; "no evidence of a dose-response relationship"; "Chronic alarm fatigue resulting from long term exposure to nonactionable alarms" (hypothesis) | one unit | ARGUES THE OTHER WAY on short-term repetition |
| S7 | Vance, Kirwan, Bjornn, Jenkins & Anderson, CHI 2017, "What Do We Really Know about How Habituation to Warnings Occurs Over Time?" — https://www.cl.cam.ac.uk/events/shb/2017/vance1.pdf | E (replications not fetched) | "a dramatic drop in attention ... after only the second warning exposure"; "participants did not see the warnings for a 24-hour period between computing sessions." "Unfortunately, this wasn't enough to offset continued warning exposure."; "the polymorphic warning design was substantially more resistant to habituation" | lab security warnings | AGAINST O3 (identical message, 24 h gap, no recovery); varied content resists habituation |
| S8 | Pop-Eleches et al., RCT of SMS reminders, PMC3718389 (AIDS 2011) — https://pmc.ncbi.nlm.nih.gov/articles/PMC3718389/ | E (RCT, replication not fetched) | weekly: "53% ... achieved adherence of at least 90%" vs 40% control (P=0.03); daily "not significantly greater ... (41 vs. 40%, P = 0.92)"; "Habituation ... may explain this finding." | one person, a phone, SMS (closest channel); a routine, not an incident | AGAINST O3 (daily ≈ control); nearest support for a WEEKLY cadence (O5) |
| S9 | Google SRE book, "Being On-Call" — https://sre.google/sre-book/being-on-call/ | B (Google sells cloud and SRE services) | "All paging alerts should also be actionable."; "should be tweaked to approach a 1:1 alert/incident ratio." | on-call teams | AGAINST several messages per incident (O3, O4) |
| S10 | Google SRE book, "Monitoring Distributed Systems" — https://sre.google/sre-book/monitoring-distributed-systems/ | B (as S9) | "Pages should be about a novel problem or an event that hasn't been seen before."; "only nag a human when a problem is both already ongoing and contributing to real symptoms" | engineering team | ARGUES AGAINST repeating; allows a nag only on conditions |
| S11 | PagerDuty docs, Escalation Policies — https://docs.pagerduty.com/incident-management/schedules/escalation-policies | B (sells incident-response SaaS) | "An escalation policy can be repeated up to nine times."; then it "will stay assigned to the last user and will not continue to notify"; "If an acknowledged incident re-triggers, it resumes following the escalation policy." | multi-person, minutes | a capped repeat then silence (O1's shape); an acked incident that re-triggers pages again (CL-1225's mechanism) |
| S12 | Atlassian JSM (Opsgenie) docs, escalation policy — https://support.atlassian.com/jira-service-management-cloud/docs/create-edit-delete-an-escalation-policy/ | B (sells on-call software) | "You can set an escalation to repeat 20 times at the maximum for a single alert." | product | capped repeats |
| S13 | incident.io docs, "Repeating acknowledged escalations" — https://docs.incident.io/on-call/repeating-acknowledged-escalations | B (sells incident-management SaaS) | "The minimum interval is 5 minutes and the maximum is 4 days."; "Re-escalations stop after 7 days from when the original escalation was created, even if the alert is still firing."; "Resolving the alert is how you stop repeats." | product | nearest to O3/O4; its 7-day stop would also have silenced our 44 keys |
| S14 | Prometheus Alertmanager configuration docs — https://prometheus.io/docs/alerting/latest/configuration/ | C (design default, not a measurement) | `repeat_interval` "How long to wait before repeating the last notification." default `4h` | open source | O3's shape, uncapped |

**Arguing the other way (required):** S10, S1, S3, S4 and S7/S8 argue against repeating a standing
alert; S6 argues against the claim that short-term repetition slows response.

**At each break.** O1's break (the 55.7 d silence) is what S2 names: a standing alarm must
"reappear ... so that they are not forgotten" and be listed. O3's break (42.8 a day) is what S7
and S8 predict: a daily identical repeat habituates and did no better than none. O4's backoff has
NO source: any doubling schedule would be chosen a priori; the nearest figures are S13's design
limits. O2's and O5's break (the 4,096-character limit) is our channel's, and S2/S3's stale LIST
is the form the standards give.

**NOT USED (abstract only or not obtained):** Cvach 2012 (Biomed Instrum Technol 46(4), CAPTCHA);
Sendelbach & Funk 2013 (AACN Adv Crit Care 24(4), no free full text); Bliss, Gilson & Deaton 1995
(Ergonomics 38(11), abstract only); ANSI/ISA-18.2, IEC 62682, EEMUA 191 (paywalled; whether any
carries a re-alarm clause is UNKNOWN); Vance et al. MISQ 2018 (403). Literature access for these is
an ask to Hussain through amos-assistant (addendum 1833), not a reason to lean on abstracts.

**E, worth pre-registering:** no source measures response to a TRUE, owner-only, multi-day incident
on a one-person channel; time-to-ack after each re-notification, by schedule and by varied vs
identical content, is the measurement the estate could make once a schedule runs.

## 4. Step 1 (added options O6, O6b) — broken alone, on our stores

Refining O2 against the 4,096 limit adds two options, each broken here before any
recommendation (`research/data/R-F285/break_o6.py`, output `break_o6.out`, same live outbox,
now = 1798160444). The list covers every UNRESOLVED P1, acknowledged or not, because CL-1225's
fix makes an acked key resolvable: 104 unresolved P1 (27 acknowledged).

| Option | Measured | Break |
|---|---|---|
| O6 — O2 as its OWN silent daily message (the activity message's pattern), one line per key oldest-first inside a 3,500-character budget, the rest grouped "and N more: family xN" | 41 named, 63 grouped, 3,606 characters | oldest-first lets the old noise (`WO-`, `t2:*:VOID`, `clear_refused:*`) fill the budget, and the NEWEST families fall into the tail: all five `ibkr:` gateway keys (the incident CL-1224 was raised for) are only "ibkr x4" at the end |
| O6b — O6, but EVERY key family first (count, unacknowledged count, oldest and newest age), then per-key lines, unacknowledged first and oldest first, inside what is left | 9 families, all named; 36 of 104 keys named; 3,504 characters | no family is ever dropped; a single key can still be unnamed when its family holds many (`clear_refused` x56), and it is then seen only as its family's count and ages. A budget of characters is a NEW NUMBER (3,500, chosen a priori under `content.MAX_LEN` 4,096 with room for the header) |

## 5. Step 3 — refine, and the RECOMMENDATION (R-CL1224-1, PROVISIONAL)

**Recommendation: O6b.** Once a day at the digest hour, a SILENT message of its own, "standing
incidents", lists every unresolved P1 (acknowledged or not): one line per key FAMILY first (count,
how many unacknowledged, oldest and newest age), then one line per key, unacknowledged first and
oldest first, each with its original age (days open, since its first send's day), days since last
sent and sends, and "source not read" where CL-1226 holds the key `unobserved`, inside a
3,500-character budget; the rest is never dropped silently, it is in its family's line. Recorded
as its own outbox kind `standing` (key `digest:{day}:standing`), so a failed message retries
without re-sending the digest. **The P1 send policy itself is unchanged**: once, one repeat at
24 h, as addendum 550 ratified; no per-key re-send is added.

**Why, from steps 1 and 2.**
- O1 leaves a standing incident unseen for 55.7 d (step 1), the failure S2 names ("reappear ... so
  that they are not forgotten") and that W08.05 forbids (original age not shown).
- O3 and O4 add 42.8 and 8.9 sounding messages a day (step 1) to 9.2 first sends; S7 found a
  24 h gap did not restore attention to a repeated warning, S8 found daily reminders no better than
  none, S9/S10 ask a page to be novel and 1:1 with its incident, and no source supports O4's
  backoff (it would be a priori). Most standing keys are not owner-actionable, so a per-key
  repeat repeats noise: the remedy S1 and S3 name for stale alarms is a reviewed LIST and fixing
  the bad actors, which is what a list makes visible.
- O5 keeps a 7 d blind spot; S8's weekly result is for a routine, not an incident.
- O2/O6 break on the 4,096 limit or drop the newest families (section 4); O6b names every family
  in 3,504 characters on today's 104 keys.
- O6b varies its content daily (ages move), the property S7 found resists habituation; it is
  silent, so it adds no sound.

**What stays Hussain's** (the ruling cell's own words): whether a standing P1 should ALSO
re-escalate with sound "by age, by impact or by missing owner response, at what cadence". This
build answers the digest half provisionally and adds no sounding cadence; a cadence would be a
new number in a decision path that step 2 found no source for.

**Criteria pooling, fixed here before any prediction:** every gate criterion is a COUNT of
breaches pooled over all worlds of one seed, required to be 0 at each seed separately.

**Break-test of the recommendation (the seven items).** Reused holdout: none (no fitted figure).
Hindsight labels: none (the list is a reading of the record). Small N: the step-1 legs are one
live outbox, 760 keys, one notifier, so the keys are not independent of the mechanism; the gate
resamples worlds to test the rendering, not to estimate a rate. Uncounted trials: options O1-O6b
all recorded here. Cost differences: one silent message a day. A settled ruling it re-opens:
addendum 550's tier design is NOT changed (sends identical); the digest's count-only line is
added to, not replaced. An existing module it duplicates: `rules.digest` and the activity section
(F129) — the list is a third daily message of the same pattern because the digest is already at
the limit (`content.MAX_LEN`, F129's reason for its own message).

## 6. Pre-registration (step 4) — the gate for R-CL1224-1

Committed before any of the code it evaluates is written or run. The gate is
`scripts/mc_cl1224_standing_list.py`, committed ALONE after this section and before any scored
run, with an `R24` literal carrying these criteria. It drives the SHIPPED path: the outbox fold
(`outbox.fold`), `queue.plan` for the per-key decisions, and the shipped standing-list renderer
(`rules.standing_lines` rendered by `content.render_standing`, the functions loop_alerts calls).

**Worlds.** Seeds: fixed 1224 and fresh = the run day (YYYYMMDD). 300 worlds per seed. A world
holds 5 to 200 unresolved P1 keys (uniform), each drawn with a family from the live outbox's
unresolved-P1 family mix (section 4: `clear_refused`, `WO-`, `t2`, `input`, `ibkr`, ...; key
bodies random, 10 to 70 characters), a first send 0 to 90 days before the run start, one 24 h
repeat when older than a day, acknowledged with probability 27/104 (the live share), and
`unobserved` today with probability 0.1 (chosen a priori). The world runs 14 days with one poll
a day at the digest hour; each day 0 to 3 keys resolve and 0 to 3 new keys first-send (uniform).
**Criteria (counts of breaches pooled over one seed's worlds; each must be 0 at EACH seed):**
- G1 every family that holds an unresolved P1 key on a day is NAMED on that day's message
- G2 every message is at most 4,096 characters (`content.MAX_LEN`) and carries no truncation mark
- G3 every family line carries its count, its unacknowledged count and its oldest age in days;
  every key line carries its days open and days since last sent
- G4 the per-key decisions of `queue.plan` with the list on are IDENTICAL to those with it off
  (the list adds no sounding send and changes no P1 send: addendum 550 untouched)
- G5 no unresolved P1 key goes a day without appearing, named or in its family's line
- G6 every key held `unobserved` that is named carries "source not read"
**Plants, which MUST go RED:** `--plant-none` (no list: the status quo O1) breaches G1 and G5;
`--plant-oldest` (O6: oldest-first key lines, tail as "family xN" without ages) breaches G3.
**Reported, not gated:** keys named per world, families per world, message length distribution.
**Materiality.** Each criterion is a defect the owner would read wrong on that day (a family
missing, a cut message, an age not shown, a send changed), so a single breach is material: the
bar is zero, not a rate. Results are written to `artifacts/R-CL1224/gate.json` and committed
separately, citing this section's commit.

## 7. Results (step 4) — the gate against pre-registration 9f415341

Gate `scripts/mc_cl1224_standing_list.py`, committed alone at 82777807 (blob f4380e01bc16), after
pre-registration 9f415341 and before any scored run; not edited since. Seeds 1224 and 20261225,
300 worlds each, on the shipped path. Records: `artifacts/R-CL1224/gate.json`,
`gate_plant_none.json`, `gate_plant_oldest.json`; console lines `research/data/R-F285/gate_runs.out`.

| Run | G1 | G2 | G3 | G4 | G5 | G6 | Verdict |
|---|---|---|---|---|---|---|---|
| R-CL1224-1, seed 1224 | 0 | 0 | 0 | 0 | 0 | 0 | GREEN |
| R-CL1224-1, seed 20261225 | 0 | 0 | 0 | 0 | 0 | 0 | GREEN |
| `--plant-none` (O1), seed 1224 / 20261225 | 38,376 / 37,961 | 0 | 0 | 0 | 434,645 / 414,051 | 0 | RED, as required (G1, G5) |
| `--plant-oldest` (O6), seed 1224 / 20261225 | 38,376 / 37,961 | 0 | 3,603 / 3,388 | 0 | 283,794 / 265,072 | 15,064 / 14,874 | RED, as required (G3) |

Reported, not gated: longest message 3,534 characters (limit 4,096); keys named per day, mean 24.0.
A disclosed change made BEFORE the scored run and after a 20-world smoke run: the family line
gained ", N source not read" (a unit test found that an `unobserved` key not fitting the budget
lost its mark). The scored records above are of that final code; the gate was not edited.
**The recommendation is unchanged: O6b, PROVISIONAL R-CL1224-1.**

## 8. The drill's legs for the cluster (CL-1224, CL-1225, CL-1226, CL-1280, CL-1356)

**Route (R4).** Each defect claim with its file and quote, answered at the step named:
- CL-1225: `adaptive_apex/alerts/queue.py`, "if key in keys or not st.open:" with `outbox.py`
  "Open = sent at least once, not acknowledged, not resolved." Step 2 (the failing thing's own
  docstring) contradicts it: `fold`'s docstring says "the same source id firing again is the same
  fault back", which an acked key can never reach. Step 5 (the store): 29 acked keys, none with any
  row after its ack; 10 P1 keys resolved more than once with no send between (silent recurrence).
- CL-1226: `queue.py` resolves "every open key not among the candidates"; `rules.ibkr_session`
  "A record older than `STALE_S` says nothing here". Step 4 (the consumer): the queue cannot tell
  unobserved from ended; clause (b): the diagnostic reaches only a count.
- CL-1280: `telegram.py` `_ack`, row = kind, at, day, key, tier, via. Step 5: all 30 ack rows carry
  only {at, day, key, kind, tier, via} (+ release).
- CL-1356: `rules.ruling_raised`, "The NEWEST addendum's RULINGS line". Step 5: 160 of 185
  `addendum:` keys resolved, every one "no longer a candidate".
- CL-1224: `queue.py` P1 branch "repeated ONCE at P1_REPEAT_S (24 h)". Step 6 (the ledger): the
  design is addendum 550's ruling, so the defect is real AND a settled ruling: Hussain's.

**Differential.** (a) the resolution predicate is wrong (CL-1225) vs (b) acks should never be
resolved by design — refuted by addendum 550's own words (repeats "stopped by the ack", not the
incident ended) and S11 ("If an acknowledged incident re-triggers, it resumes"). (c) rules should
emit candidates for unread sources (CL-1226) vs (d) the queue should know which rules were read —
(c) would page every unreadable source as if the condition stood; (d) holds the incident as it
was, which is what the record knows. (e) read all blocks as sendable (CL-1356) vs (f) sustain
already-sent raises only — (e) floods the phone with 72 never-sent historical raises (the row's
own count); (f) resolves by answer and sends only raises newer than the notifier's mark.

**Gap (R3).** Missing: an incident lifecycle that follows the condition. Today an ack mutes a key
for good, a lost observation reads as recovery, an ack names no actor, a newer addendum answers a
ruling, and a standing P1 disappears from the phone after day 2. **What the mechanism does that
the checks do not require:** `Reach` holds EVERY rule's keys, not only `ibkr_session`'s (36 rules,
a test pins the table against `evaluate_reach`); a P1 recurrence pages (the row named P0 keys);
the standing list carries acked and unobserved keys too; ack provenance covers mute as well.

**Classification.** No money, venue order, universe or compliance act; no §51 or §46.3 amendment;
no append-only rewrite. The phone send is the existing channel. CL-1224 adds a NEW NUMBER
(`STANDING_BUDGET` 3,500, a priori) and touches a ratified design, so it is built PROVISIONAL
under 0766b79b and goes to Hussain through amos-assistant; the other four rows carry `no`.

**Pre-mortem.** In a month this failed because: (1) a rule's benign zero-candidate diagnostic
(e.g. `reask_due` "no tester row carries regime_sizing_shadow") holds its keys `unobserved`
forever — conservative, visible on the standing list as "source not read", never a false resolve;
(2) a flapping stable P1 key pages on every recurrence — measured: 10 such keys in 82 days, and
P0 already behaves so (129 recurrences, 31 within 1 h); (3) `_still_owed_addenda` reads the whole
ledger each poll — 3.8 s on the live root, measured; (4) the standing message is ignored like the
digest — then the cadence question is Hussain's, which this note leaves open.

**Reconciliation.** Code (what runs) vs vault (what was ruled) vs research (what is known):
addendum 550 ruled P1 "once, one repeat" with no source for "repeat once" (the research leg found
none in `research/R-ALERTS-notifications.md` §5): an unbuilt intent of the standards (S2's stale
list) and an assumption nobody sourced. Ack semantics: code muted forever, the ruling said
"stopped by the ack" (repeats), S11 says re-trigger resumes: code was the stale party. The digest
docstring says "Composes NO overall number" and the count-only line is that rule's honest output,
not a defect of it; the list is a new message beside it.

**Own measurement (measured on this tree).** Live outbox, read-only:
`research/data/R-F285/measure_outbox.out`, `break_options.out`, `break_o6.out`,
`ruling_raised_live.out` (the new `ruling_raised` on the live root: 208 sustain-only candidates,
0 sendable, 3 keys resolved by the sitting's reader in 3.8 s).

**Simulation leg:** scripts/mc_cl1224_standing_list.py (R24 literal; sections 6-7). The
per-row mechanisms (CL-1225, CL-1226, CL-1280, CL-1356) move no figure; their planted runs are
**Simulation leg (planted run):** tests/test_f285_alert_incident_lifecycle.py — 13 of 16 fail on
8005ed96 (the code before F285), the three that pass there are the healthy twins
(`test_cl1225_twin_*`) and the send-policy pin, `research/data/R-F285/plants_on_8005ed96.out`.

**Missed scenarios the research covered.** S2's "reappear after a preset time" (shelved alarms
return) is not built: a mute still lapses only by its own time box (`MUTES`), unchanged. S13's
re-notify-after-ack is not built: an ack still stops repeats; the list shows acked keys daily.

**Agreement:** the three legs agree that a standing incident must stay visible with its age
(code: 55.7 d silence measured; vault: W08.05 and the row; research: S2, S3) and that daily
identical sounding repeats are the wrong remedy (step 1: 42.8 a day; S7, S8, S10). They DISAGREE
on cadence: S8 favours weekly, S13 allows up to 4 days, our record shows the actionable keys
(`ibkr:`) are acked within hours; the build takes the silent DAILY list and leaves any sounding
cadence to Hussain.

**Graded leg, by grade first** (the section 3 sources read in full; columns as `tools/r24_conformance.py` reads them):

| Grade | Source | What it decides or shapes here |
|---|---|---|
| A | S1 Wang, Yang, Chen & Shah, IEEE T-ASE 13(2) 2016, read in full | stale = long-standing nuisance; remedy is redesign, not repeats |
| A | S4 Michels et al., BMC Nursing 24:664 (2025), read in full | repetition of non-actionable alarms desensitises |
| B | S2 Siemens ISA-18.2 white paper 2010 (sells PCS 7 alarm management), read in full | a stale-alarm list filtered by time in alarm; shelved alarms "not forgotten" |
| B | S3 IChemE LC 0151_21 2021 (sells training and guidance), read in full | stale-alarm list resolved by bad-actor work |
| B | S9/S10 Google SRE book (sells cloud and SRE services), read in full | pages novel and 1:1 with incidents |
| B | S11 PagerDuty docs (sells incident-response SaaS), read in full | an acked incident that re-triggers resumes paging (CL-1225) |
| B | S13 incident.io docs (sells incident-management SaaS), read in full | re-notify interval max 4 d, stop at 7 d (design limits, not measured) |
