# R-CL1186-1 — may the release gate compare against a base side that ran only part of its suite? (F352-RELEASE-GATE-KEPT-KINDS, session A8, worktree wt-A8, 2026-12-24)

**Four-step: step 1 of 4**

Row CL-1186 (vault `05-build/open-items.md`; audit R06, W02.03 / W02.04). Moved into F352 by A4 on
2026-12-21 as a kept kind under addendum 1798 ("live orders or money, order path": the release gate decides
which code the standing loops run). The ask is Hussain's; this note brings it READY. amos-assistant,
2026-12-24: *"Yes, start CL-1186's four steps and bring the ask when it's READY."*

## 1. Route (R4)

The claim, with its file and quote: `adaptive_apex/governance/suite_compare.py` `compare` guards an EMPTY
base only — *"if base is not None and not base: ... status=NONE ... 'nothing selected at base: nothing
measured, never PASS'"* — and builds regressions only from `suspects(base, cand)`, *"Items GREEN at base and
anything else (or absent) at candidate"*. Nothing reads how much of its own suite the base side ran.
`tools/release.py` `_gate_body` then takes `new = [x["item"] for x in compared["regressions"]]`.

1. Own cached data: the release stamps (section 6.1). Answers: the defect happened once, on the adopted
   release r20261207-0ba5bb7.
2. The docstring: `suite_compare`'s module docstring states the rule *"a side with no result file reads
   INCOMPLETE (CL-366's rule, kept)"* — a side that ran partially HAS a result file, so the rule's intent
   (a side that did not finish measures nothing) is not reached by its letter. An **unbuilt intent**.
3. Provenance and scope: CL-370 (R-CL244-12, ruled addendum 869) built the comparison; its scope names no
   partial side. Clause (b): silence is not an explanation.
4. Consumer: `cmd_adopt` refuses only `g != "PASS"` without `--interim`. A partial base whose few items
   are GREEN reads PASS (section 6.2), so a release could adopt PLAINLY on a comparison that measured almost
   nothing. The claim SURVIVES the routing.

## 2. Differential

- D1 (the row's): the comparison accepts a partial base as comparable. Evidence: section 6.2, PASS on a
  9-GREEN 10-item base with an unseen regression.
- D2: the base side ran in an export missing files (an export defect, not a comparison defect). Not
  separable on the record: the base run's raw output was in a removed temporary export (the row: *"Cause
  of the base side's 10-item collection: NOT measured"*). Whatever the cause, D1 is the mechanism that let
  it through; D2 stays a named unknown, not a premise.
- D3: the display hid it (top-level FAIL from the mc gates masked UNGATED). True (section 6.1, 0ba5bb7:
  gate FAIL, comparison UNGATED, NEW failures 0), but a display fix leaves D1's PASS path open.

## 3. Gap (R3)

Missing: any reading of whether each side ran the suite it collected. Today, in its absence, a side that
reports a fraction of its tests is compared as if whole: with no GREEN item it reads UNGATED (carried only
when no regression and no mc FAIL), with some GREEN items it reads PASS, and `NEW failures: none` is printed
either way.

## 4. Classification (drill step 6)

A release-gate verdict is the order path's gate (the code the standing loops run): a kept kind (addendum
1798), and any tolerance on a count is a NEW NUMBER in a decision path. STOP: the choice is Hussain's. No
build before his ruling.

## 5. Pre-mortem

- A rule keyed to "fewer than the base's own earlier count" refuses a healthy base because a lane's
  deselection list moved by one test (measured: 12,485 vs 12,484, section 6.1).
- A rule keyed to a ratio against the candidate refuses a healthy release that added many tests (the
  healthy ratio ran 0.84 to 0.90, section 6.1).
- A collect-only witness disagrees with the run for a reason that is not a partial run (serial lane,
  retry, an item that errors at collection), and refuses every release.
- Display only: the next partial base with some GREEN items adopts plainly.

## 6. Step 1: each option broken alone on our stores

### 6.1 The stores (census, derived from data)

Every `RELEASE.json` under `C:/dev/AdaptiveApex/releases` (18 folders), read by
`research/data/R-CL1186/stamps_census.py`, record `research/data/R-CL1186/stamps_census.txt`. Eight builds
carry a suite comparison:

| release | base | base collected | candidate collected | the base commit's OWN candidate count when it was built | comparison |
|---|---|---|---|---|---|
| r20261027-21e165f | r20261017-556c49d | 9,495 | 10,610 | none stamped (first release) | FAIL |
| r20261028-8b3c5e4 | r20261017-556c49d | 9,495 | 10,938 | none stamped | FAIL |
| r20261028-c10a975 | r20261017-556c49d | 9,495 | 10,871 | none stamped | FAIL |
| r20261029-dad8600 | r20261028-c10a975 | 10,871 | 11,134 | 10,871 | FAIL |
| r20261111-b88fad4 | r20261028-c10a975 | 10,871 | 12,484 | 10,871 | FAIL |
| r20261118-9af1181 | r20261111-b88fad4 | 12,485 | 14,871 | 12,484 | FAIL |
| r20261119-784e31a | r20261118-9af1181 | 14,871 | 15,619 | 14,871 | FAIL |
| **r20261207-0ba5bb7** | r20261118-9af1181 | **10** | 18,505 | **14,871** | **UNGATED** |
| r20261223-7f9cd1f | r20261207-0ba5bb7 | 18,505 | 20,799 | 18,505 | FAIL |

Findings: (a) in six of six healthy builds with a reference, the base side collected what that commit
collected as its own candidate, exactly in five and +1 in one; (b) the one bad base ran 10 of 14,871
(0.07%) in 64.3 s against healthy base runs of 693 to 9,909 s; (c) base/candidate ratio in healthy builds
ranged 0.840 (12,485 / 14,871) to 0.894 (9,495 / 10,610); (d) the base side's exit code was 1 in every
build, healthy or not, so the exit code separates nothing.

### 6.2 What the comparison says of a partial base, on HEAD's own function

`research/data/R-CL1186/partial_base_reads.py` (record `partial_base_reads.txt`) calls `SC.compare` at
d7ebd8760 with a candidate of 18,505 items carrying one real regression (t3):

- full base: **FAIL**, 1 regression (correct);
- 10-item base, none GREEN (0ba5bb7's shape): **UNGATED**, 0 regressions;
- 10-item base, 9 GREEN, t3 never reached: **PASS**, 0 regressions. A plain `adopt` accepts PASS.

### 6.3 The options, each broken alone

- **K0 status quo.** Breaks on 6.2: PASS on a partial base with an unseen regression.
- **K1 display only:** print the comparison's own status and both collected counts beside NEW failures.
  Breaks on 6.2 too: the verdict is still PASS and a plain adopt still takes it. Necessary, not sufficient.
- **K2 the base's own earlier count:** the base side must collect at least what its commit collected as a
  candidate, within a tolerance t. With t = 0 all six healthy builds pass (12,485 against 12,484 is one
  MORE), but that +1 shows the count drifts between builds of the same commit, so a one-test drift the
  other way would refuse a healthy base. Needs a stamped reference
  (none for the first three builds) and a number. Separates 6.1's bad build by four orders of magnitude.
- **K3 a same-call witness:** each side's reported items must equal that same side's own `--collect-only`
  count under the same argv in the same call; fewer reported reads INCOMPLETE, naming the shortfall. No
  tunable number; one collect pass per side costs 38 s wall for 21,214 items at HEAD 53fdf224
  (`research/data/R-CL1186/collect_only_head.txt`), against healthy base runs of 693 to 9,909 s. Unbroken on 6.1 so far; its
  risk is the pre-mortem's third bullet, to be broken in step 4.
- **K4 a ratio against the candidate:** base / candidate below r reads INCOMPLETE. Healthy ratios fell to
  0.840; any r is a tuned number that a large test-adding release crosses. Breaks on 6.1(c).

### 6.4 K3's own risk, planted (measured 2026-12-24, before step 2)

`research/data/R-CL1186/k3_xdist_plant/` (README carries both runs; planted files kept as `.py.txt`):

- A crashed xdist worker's item IS reported (as `error`), skipped items are reported, and a collection error
  adds one entry: JUnit held 12 entries for "11 tests collected, 1 error". So in a run that finishes, the
  report holds every collected item, and a K3 witness reads equal (the pre-mortem's third bullet does not
  fire on a crash or a skip; a collection error must be counted on both sides alike).
- Once xdist stops replacing crashed workers (`--max-worker-restart` exhausted), the rest is never reported:
  51 collected, 13 reported, exit 1, 2.67 s. That is 0ba5bb7's base signature (10 of 14,871, exit 1,
  64.3 s). It is NOT proof of that side's cause, whose output is gone (D2 stays unknown); it is proof that
  K3 separates a truncated side and that the exit code (1 in both) does not.

Step 2 reads the sources; step 3 refines K1-K4 and recommends; step 4 pre-registers and runs the gate.
