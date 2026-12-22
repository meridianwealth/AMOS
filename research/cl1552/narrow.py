"""CL-1552 variants of witness_step's round-5 stale-close identity, built from the module's OWN
source by one textual substitution (no hand copy): WIDE = as built (a trailing print equal to ANY
price of the session before); NARROW = equal to the session before's LAST print only, the identity
misplaced_prints carries since CL-1549 (93fb4eea)."""
import inspect
from adaptive_apex.series import split_adjust as sa

WIDE = sa.witness_step
_SRC = inspect.getsource(WIDE)
_OLD = "any(abs(v[k] - x) <= 1e-9 * abs(x) for x in prev)"
assert _SRC.count(_OLD) == 1, "witness_step's identity line moved"
_NS = dict(vars(sa))
exec(compile(_SRC.replace(_OLD, "any(abs(v[k] - x) <= 1e-9 * abs(x) for x in prev[-1:])"),
             "witness_step_narrow", "exec"), _NS)
NARROW = _NS["witness_step"]


def use(which):
    sa.witness_step = {"wide": WIDE, "narrow": NARROW}[which]
