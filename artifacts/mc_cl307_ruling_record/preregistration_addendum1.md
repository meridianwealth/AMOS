# CL-307 — pre-registration ADDENDUM 1 (2026-10-17), written before the gate's first run

*`preregistration.md` (sha1 in `prereg_sha1.txt`) is unchanged. This file's
sha1 is in `prereg_addendum1_sha1.txt`.*

## What was seen before writing this (disclosed)

- **The dry runs:** five dry runs of `tools/record_ruling.py` against a clone
  of vault HEAD 62c65a4, with no write:
  - (751, CL-279), (765, CL-284), (759, CL-143) and (768, CL-72) planned to
    leave the queue;
  - (764, CL-48, still open) planned to stay.
- **The plant measurement:** the `whole_file` plant as first coded (split on
  `" | "`, strip, rejoin) changes 0 of the 301 fault rows on that clone, so it
  could never read RED. It is implemented as the pre-registration words it,
  "a split-and-rejoin": split on the bare `|`, strip, rejoin with `" | "`.
  That changes all 301.
- **The CL-48 finding:** addendum 764's RULINGS line names `R-CL48-1` and never
  `CL-48`. The writer's step (a) accepts a ruling id OF the row (`R-CLnn-k`)
  only with `--still-open`, which keeps the row queued. The sitting's ledger
  reader (act 2) never accepts that form. This narrows S3 and does not change
  it.

## W3, read unambiguously

The pre-registration's W3 sentence and its plant table disagree on which
outcome is RED. The reading, fixed here before any gate run:

**W3:** on a row whose lead was REPLACED (the CL-279 shape), the clean writer
recovers the lead, writes the cell, and the row leaves the queue. No run ever
ends WRITTEN while the row is still queued.

- `keep_lead`: the writer refuses, so the ruled row stays blocked. W3 is RED,
  as the plant table says.
- `keep_lead` + `no_requeue_check`: the row is written and still queued. W3 is
  RED.

## Seeds

- Fixed: 20261017 and 7.
- Fresh: 1017, run once and recorded.

Each seed draws 3 OPEN fault rows whose cell reads OWED from the clone's
register, and a synthetic addendum 99001 that rules them is appended to a
COPY of the ledger. The real ledger and the real vault are never written.
