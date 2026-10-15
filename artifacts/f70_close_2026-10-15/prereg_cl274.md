# CL-274 — F70 gate S6's line: pre-registration (prod-18, 2026-10-15)

Written and hashed BEFORE the check is changed. CL-274 is a defect IN THE
CHECK (fault row, logged by addendum 732): S6 demands an exact application of
every witness-path split standing WITNESS_PLACE_K NOMINAL deviations, while the
code places on the ESTIMATED deviation; near the line the estimate is larger
and the code refuses fail-closed, which S6 reads RED. This act changes the
check and builds nothing (R3: never in the same act as a build).

**The repair.** S6 splits at S1's existing "well above the noise" (2 x the
multiple):
* z_nominal >= 2 x WITNESS_PLACE_K: APPLIED exactly (unchanged demand);
* WITNESS_PLACE_K <= z_nominal < 2 x WITNESS_PLACE_K: APPLIED exactly, OR refused
  FAIL-CLOSED - NOT_THE_RATIO, UNDISCRIMINATED or DISAGREES with the series
  served unchanged. ALREADY_ADJUSTED there is still RED (a raw split read as
  adjusted is never a fail-closed refusal).

**Refutation rule, fixed now.** The repair is adopted only if ALL hold:
1. S6 is GREEN on the two seeds where it was RED on HEAD (20261535, 20261538),
   and each was RED ONLY through the band (no row at or above 2K fails);
2. plant `raw_witness` still turns S6 RED on 20261013, and every other plant's
   verdict is unchanged;
3. S6 is GREEN on ten seeds never run by any F70 design: 20261901..20261910;
4. no APPLIED row anywhere in S6's scope is inexact (unchanged from HEAD).
If any fails, the repair is dropped and CL-274 is recorded as such.
