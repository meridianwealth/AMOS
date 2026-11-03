# CL-517: amendment 3 to the pre-registration

Written 2026-11-03 by session adaptive-apex-oneclick-prod-e0, after the first run
of I9 and before any other run of it. The earlier files are unchanged.

## What the first I9 run showed

A5's revert clause was worded as "the same 4h plan falls back with NO_LATENCY".
The run read the revert correctly: no bar was executable, and every bar fell back
to the next close.

The REASON it carried was "no execution-delay record". With no record at all,
`measured_latency_s` names that reason, and the plan has carried it since
R-CL476-1. NO_LATENCY is the reason only when a record exists and leaves a leg
unbounded.

So the clause asserted a string, not the behaviour. It was a false invariant of
the gate, found by running it.

## A7: the revert clause, as a twin

With DELAY_BOUND_POLICY "next_close", the 4h plan's inner prices, executable
flags and reasons EQUAL those of the same plan built with `DELAY_BOUNDS` emptied:
the loop exactly as it was before R-CL517-2. No bar is executable in either. This
tests what (v) of the ruling says the word does: it reverts to the next-close
fallback.

Every other clause of I9, and I1 to I10, is unchanged.
