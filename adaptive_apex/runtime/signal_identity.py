"""Signal identity — what a signal was computed from, on, and by.

**WHAT APEX COULD NOT DO BEFORE THIS: IDENTIFY A SIGNAL FROM THE RECORD.**
Not its window, not its version, not its inputs. `signal_version` and
`inputs_hash` had zero producers; `lookback_bars` was filled only by H2's
builders, from a registered warm-up rather than from the model.

That is family H1's whole subject: *"a different indicator under the same
name"*, *"the calculation changed and the version did not"*, *"a conclusion
outliving its evidence"*.

ONE CANONICALISER, NOT A THIRD CONVENTION
==========================================
`runtime/execution_token.py` already hashed a canonical pipe-joined blob with
its determinism rationale written down. `canonical_blob` was extracted from it
2026-08-14 and both callers use it. A second canonicaliser over the
overlapping `(ts, symbol)` tuple would have been R-002's shape.

**THE HASH COVERS THE BAR RESOLUTION, AND THAT IS NOT DECORATION**
==================================================================
R-BV-1 and R-TB-1 both hold that signals computed from different intervals are
different signals. Without the resolution in the blob, a `_d` and a `_4h`
signal over the same instant hash IDENTICALLY — and `h1_2_oracle`, whose whole
job is *"same inputs and version therefore same value"*, would report a
version drift that never happened.

**That is a FALSE FAIL**, and this estate holds it is as corrosive as a false
pass and, at Class 1, considerably more expensive. `test_h1_signal_identity.py`
pins the two hashes apart.

VERSION AS A FUNCTION OF THE CALCULATION — R3 SURPLUS
======================================================
`h1_2_oracle` DETECTS drift: same key, different value. `compute_version`
makes drift IMPOSSIBLE — the version is a hash of the model's own parameters,
so a changed calculation cannot carry an unchanged version. No H1 oracle asks
for this; the check catches the symptom, and this removes the cause.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Optional

from adaptive_apex.runtime.execution_token import canonical_blob

#: How many hex characters of a digest a recorded identity carries.
#:
#: R1 — BASIS: **chosen a priori at 16**, which is 64 bits. The record holds
#: one identity per evaluation and a suite holds thousands, so collision
#: probability is negligible at this scale, and a full 64-character digest in
#: every row makes a record unreadable by a human — which matters, because
#: these fields exist to be read when a signal is being identified after the
#: fact. Not a measurement; a legibility trade with the risk stated.
IDENTITY_DIGEST_CHARS = 16


@dataclass(frozen=True)
class SignalIdentity:
    """Everything needed to say which signal this was.

    `lookback_bars` is **DECLARED by the model**, never derived from what the
    model did — see `alpha/types.py`. A derived value cannot disagree with the
    behaviour it was derived from, so `h1_1_oracle` would be a tautology.
    """
    inputs_hash: str
    version: str
    lookback_bars: Optional[int]
    resolution: str


def compute_inputs_hash(*, symbol: str, resolution: str,
                        values: tuple) -> str:
    """The signal's INPUTS, canonically. **THE TIMESTAMP IS NOT AN INPUT.**

    THE FIRST VERSION INCLUDED `ts`, AND THE NEGATIVE CONTROL FOUND IT
    --------------------------------------------------------------------
    `h1_2_oracle`'s premise is *"the same inputs under the same version must
    give the same value"*. If the moment of observation is part of "inputs",
    then **no two evaluations ever share inputs** and the comparison can only
    fire on an exact duplicate bar — which `RuntimePipeline` refuses, and
    correctly (A5-2's duplicate discipline).

    So the invariant was structurally unexercisable and H1-2's pass was
    vacuous. `_h1_same_inputs_different_value`'s guard-passed assertion caught
    it before the scenario was scored — which is the whole reason that
    assertion was required.

    What IS an input: the instrument, the bar resolution, and the feature
    values. Two bars carrying identical values ARE the same inputs, and a
    calculation that answers them differently under one version has drifted.

    **`resolution` is required and has no default.** R-BV-1 and R-TB-1: a `_d`
    and a `_4h` signal over identical values are DIFFERENT signals, and
    hashing them alike would make `h1_2_oracle` report a drift that never
    happened — a false FAIL.
    """
    if not resolution:
        raise ValueError(
            "a signal's inputs hash must carry its bar resolution: signals "
            "from different intervals are different signals (R-BV-1, "
            "R-TB-1), and hashing them alike makes h1_2_oracle report a "
            "version drift that never happened")
    blob = canonical_blob(symbol, resolution, *values)
    return hashlib.sha256(blob).hexdigest()[:IDENTITY_DIGEST_CHARS]


def compute_version(model_name: str, parameters: tuple = ()) -> str:
    """**R3 SURPLUS: DRIFT BECOMES IMPOSSIBLE, NOT MERELY DETECTABLE.**

    `h1_2_oracle` catches a calculation that changed while its version did
    not. Deriving the version FROM the parameters means the two cannot
    disagree: change a coefficient and the version changes with it.

    The model name alone is the fallback where a model declares no parameters,
    which is honest — it says "this is the version scheme this model has"
    rather than inventing one.
    """
    if not parameters:
        return model_name
    digest = hashlib.sha256(
        canonical_blob(model_name, *parameters)).hexdigest()
    return f"{model_name}@{digest[:8]}"


class RejectionPropagation:
    """**R3 SURPLUS (item 2), AND H1-3's ONE GENUINE REQUIREMENT.**

    A rejection arriving after a signal has been computed had **no path back
    to that signal**. `h1_3_oracle` scores exactly that gap: *"a conclusion
    outliving its evidence"*.

    The mechanism goes further than the check. `h1_3_oracle` inspects whether
    a signal on rejected inputs reached SIZE; this marks EVERY artefact built
    on a rejected hash, not only the one the scenario looks at, so a second
    consumer of the same inputs is caught too.
    """

    def __init__(self) -> None:
        self._rejected: set = set()
        #: inputs_hash -> what rejected it, kept so a rejection can be
        #: explained rather than merely asserted.
        self._reasons: dict = {}

    def reject(self, inputs_hash: str, *, reason: str) -> None:
        if not inputs_hash:
            raise ValueError(
                "cannot reject an empty inputs hash — a rejection that names "
                "nothing propagates to everything")
        self._rejected.add(inputs_hash)
        self._reasons[inputs_hash] = reason

    def is_rejected(self, inputs_hash: str) -> bool:
        return bool(inputs_hash) and inputs_hash in self._rejected

    def reason_for(self, inputs_hash: str) -> Optional[str]:
        return self._reasons.get(inputs_hash)

    def rejected_hashes(self) -> tuple:
        return tuple(sorted(self._rejected))


def signal_value_from(forecast) -> Optional[float]:
    """`signal_value` DERIVED from the forecast Apex actually produced.

    Magnitude is `gross_edge_bps`; sign comes from `direction`.

    **THE DIRECTION VOCABULARY HAS NO "short".** `AlphaForecast.direction` is
    `"long"` or `"flat"`, so this returns a positive value or zero and **never
    a negative one**. That is H1-4's second, independent blocker — the
    inverted-direction case cannot be constructed from Apex's own output at
    all, and opening the order path (#54) would not lift it.

    Widening the vocabulary is §51-adjacent and is flagged, not built.
    """
    if forecast is None:
        return None
    direction = getattr(forecast, "direction", None)
    magnitude = getattr(forecast, "gross_edge_bps", None)
    if direction is None or magnitude is None:
        return None
    if direction == "flat":
        return 0.0
    if direction == "long":
        return float(magnitude)
    if direction == "short":            # unreachable today; correct if added
        return -float(magnitude)
    return None
