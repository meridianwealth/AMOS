# Pre-registration — J5's interleaved form (CL-469, R-CL469-1, ledger addendum 1012)

Written 2026-10-30 by session adaptive-apex-oneclick-prod-07, BEFORE any interleaved run. Committed
before the first measurement; the commit is the proof of order.

## What is ruled, and what this fixes in advance

J5's BAR stays: the SHARED arm's publishes are at least 10 times the CONTEND build arm's, and none
defers. Its FORM changes from two sequential 15-second runs to interleaved alternating bursts of
equal total duration under the same load. Every run records the machine's busy share beside the
ratio. The repaired J5 replaces the old one only if solo and loaded runs agree within the
tolerance below, and both clear 10x.

## The form

- **Arms.** Two, unchanged: the CONTEND build (`kill_trial.arm_contend_journal(d, L, "defer")`)
  and SHARED (`arm_shared(d, L)`). They are the same functions the gate already runs; only the
  duration each call is given changes.
- **Bursts.** 5 per arm, L = 3.0 s each, so 15 s per arm, the old total. The order is ABBA across
  pairs (pair i runs CONTEND then SHARED for even i, SHARED then CONTEND for odd i), so a linear
  drift in load falls on both arms equally.
  - L chosen a priori: the build arm published about 10 times in 15 s on every recorded run, so
    3 s gives about 2 publishes a burst, where 1.5 s would give about 1 and leave whole bursts
    empty by quantisation.
- **Ratio.** R = (SHARED publishes summed over its bursts) / max(1, CONTEND publishes summed over
  its bursts). SHARED's deferred count, summed, must be 0.
- **Busy share.** The whole machine's busy share over the run, 1 − idle / (kernel + user) from
  `GetSystemTimes` (kernel time includes idle), read before and after. It is recorded beside R
  for each arm's bursts and for the whole run, and gates nothing.

## The measurement and the comparison

- **Code.** HEAD on 2026-10-30, a descendant of dad86005, with the interleaved arm as it will
  ship.
- **Conditions.** SOLO: nothing added. LOADED: 64 CPU burner processes (`python -c "while True:
  pass"`), one per logical core, started before the run and killed by their own PIDs after it.
- **Runs.** 3 per condition. The statistic per condition is the MEDIAN R.
- **Validity.** The LOADED condition is valid only if its median whole-run busy share is at least
  0.90; otherwise the load did not happen and nothing is decided.

## The tolerance

SOLO and LOADED AGREE iff max(median R) / min(median R) <= 2.0.

Basis, derived from the counting noise and not from the prior ratio: the build arm's count n ≈ 10
per 15 s dominates the ratio's noise. Its Poisson relative sd is about 1/sqrt(10) ≈ 0.32, against
about 0.08 for SHARED's count of about 150. A median of 3 keeps roughly that sd, so the log
difference of two medians has sd ≈ sqrt(2) × 0.3 ≈ 0.45. Agreement within about 1.5 sd is
exp(0.69) = 2.0. A wider tolerance could not distinguish a real load effect from noise; a
narrower one would refuse agreement on counting noise alone.

The prior sequential readings were read before this was written: 13.8 solo and 8.0 under 64
burners at dad86005 (CL-469's row). Their ratio, 1.7, sits inside 2.0, so the tolerance alone
would not have refused the OLD form. That is why the rule also requires BOTH medians to clear 10x.

## The decision, fixed now

- **ADOPT** the interleaved J5 iff LOADED is valid, both medians are at least 10, SHARED deferred
  is 0 in every run, and the two medians agree within 2.0.
- If LOADED's median misses 10 while SOLO clears it, the interleaved J5 is **NOT ADOPTED**, and
  the result goes to amos-assistant for Hussain as a finding about the CL-351 fix.
- If the two disagree beyond 2.0, it is **NOT ADOPTED**, and that is reported the same way.
- Until the form is adopted, a J5 RED under load stays a named carried node, not accepted.
