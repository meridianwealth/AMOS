"""The resolution vocabulary — derived from the interval, not enumerated.

R-TB-2 (2026-08-14) requires that adding a timeframe be *registering another
series*, never a rewrite. **A table of permitted resolutions would defeat
that**: a new interval would need a code change before its series could even
be named. So the canonical name is COMPUTED from the bar interval — 14400 →
``"4h"``, 86400 → ``"1d"``, 60 → ``"1m"`` — and every interval expressible in
seconds has a name without anything being added here.

Placed in `contracts/` for the reason `contracts/regime.py` is: the vocabulary
is shared by the data layer, the feature layer and the scenario oracles, and a
home inside any one of them makes the other two import from it.

THE ONE ALIAS, DECLARED
-----------------------
The daily feature contract in this estate is spelled ``close_d``, ``ema_50_d``
— not ``close_1d``. That predates this module and is carried by fixtures,
strategies and eleven test files. **One alias is recorded here rather than
renaming the contract**, because renaming it would be a change to the check
side of a great many things this build has no business touching.

It is an alias, not a table: every other resolution's suffix is derived, and a
second entry here is a change to this decision rather than an application of
it.
"""

from __future__ import annotations

#: Seconds per unit, largest first — the derivation walks this in order and
#: takes the first unit that divides the interval exactly.
_UNITS: tuple[tuple[str, int], ...] = (
    ("w", 604800),
    ("d", 86400),
    ("h", 3600),
    ("m", 60),
    ("s", 1),
)

#: THE ONE ALIAS. See the module docstring. Not a growth point.
_SUFFIX_ALIASES: dict[str, str] = {"1d": "_d"}


class ResolutionUnnameable(ValueError):
    """The interval cannot be given a canonical name."""


def resolution_name(bar_interval_seconds: float) -> str:
    """The canonical name of a bar interval.

    Derived, so a resolution nobody anticipated still has a name:

        >>> resolution_name(14400), resolution_name(86400), resolution_name(60)
        ('4h', '1d', '1m')
        >>> resolution_name(259200)
        '3d'
    """
    if bar_interval_seconds != int(bar_interval_seconds):
        raise ResolutionUnnameable(
            f"bar interval {bar_interval_seconds!r} is not a whole number of "
            "seconds. Sub-second resolutions have no name in this vocabulary "
            "yet; naming them is a decision, not a rounding.")
    seconds = int(bar_interval_seconds)
    if seconds <= 0:
        raise ResolutionUnnameable(
            f"bar interval {seconds!r} is not positive. A bar series with a "
            "zero or negative interval is not a series.")
    for label, size in _UNITS:
        if seconds % size == 0:
            return f"{seconds // size}{label}"
    raise ResolutionUnnameable(f"no unit divides {seconds}s")  # unreachable: s=1


def field_suffix(resolution: str) -> str:
    """The market-event field suffix carrying this resolution's features.

    ``"4h"`` → ``"_4h"``; ``"1d"`` → ``"_d"`` by the one declared alias.
    """
    return _SUFFIX_ALIASES.get(resolution, f"_{resolution}")


def suffix_to_resolution(suffix: str) -> str:
    """Inverse of `field_suffix`, alias included."""
    for resolution, alias in _SUFFIX_ALIASES.items():
        if alias == suffix:
            return resolution
    return suffix[1:] if suffix.startswith("_") else suffix


class ResolutionAbsent(KeyError):
    """A resolution was asked for that nothing loaded supports.

    A `KeyError` subclass so code already catching KeyError around feature
    access does not change behaviour class, while anything that reads the
    message is told which resolutions DO exist.
    """

    def __init__(self, resolution: str, available, context: str = ""):
        self.resolution = resolution
        self.available = tuple(available)
        where = f" {context}" if context else ""
        super().__init__(
            f"resolution {resolution!r} is not available{where}. Present: "
            f"{list(self.available) or 'none'}. No default and no nearest "
            "match: asking for 1h does not quietly receive 4h, on the same "
            "ground as CostRegistry.resolve. A resolution with no series "
            "behind it gets no value, because a manufactured one would be "
            "indistinguishable from a measurement (ARCH-06 §35; R-TB-2). If "
            "this resolution is needed, acquiring its series is the fix.")


class AbsentResolution:
    """Stands where a resolution's features would be, and REFUSES on touch.

    R-TB-2: *"Anything downstream requiring an unloaded resolution fails
    clearly rather than receiving a manufactured number."*

    **`None` is not clear enough.** A consumer writing `features.h4.zscore`
    against `None` gets ``AttributeError: 'NoneType' object has no attribute
    'zscore'`` — which names neither the resolution, nor why it is missing,
    nor what would fix it. This sentinel answers all three at the exact line
    that needed the value.

    It is falsey, so a consumer that wants to CHECK rather than assume writes
    ``if features.h4:`` and gets a plain answer without an exception.
    """

    __slots__ = ("resolution", "available", "context")

    def __init__(self, resolution: str, available=(), context: str = ""):
        self.resolution = resolution
        self.available = tuple(available)
        self.context = context

    def __getattr__(self, name: str):
        raise ResolutionAbsent(
            self.resolution, self.available,
            f"{self.context or 'on this path'} — asked for field {name!r}")

    def __bool__(self) -> bool:
        return False

    def __repr__(self) -> str:
        return (f"AbsentResolution({self.resolution!r}, "
                f"available={list(self.available)})")


# ---------------------------------------------------------------------------
# F11 / CL-1195 (session A1, 2026-12-10): R-TB-2 applied to ONE FIELD.
#
# `AbsentResolution` stands where a whole resolution's features would be. A
# resolution can be present while one OPTIONAL input on its event is not —
# cross-sectional breadth, a precomputed z-score, a volume pair. The feature
# builders used to manufacture those as 0.5, 0.0 and 0.0, indistinguishable
# from a measurement, which R-TB-2 forbids: *"Anything downstream requiring an
# unloaded resolution fails clearly rather than receiving a manufactured
# number."* `AbsentField` is the same answer one level down: a consumer that
# never reads the field is untouched; one that reads it fails at that line,
# naming the field and why.
# ---------------------------------------------------------------------------


class FieldAbsent(ValueError):
    """A feature field was read whose input was not on the event."""

    def __init__(self, field: str, source: str, why: str = ""):
        self.field, self.source = field, source
        super().__init__(
            f"feature field {field!r} has no value: its input {source!r} was "
            f"not on the event{(' (' + why + ')') if why else ''}. It is not "
            "defaulted, because a manufactured number is indistinguishable "
            "from a measurement (R-TB-2). Supply the input, or check the field "
            "with `if features.<resolution>.<field>:` before using it.")


class AbsentField:
    """Stands where one feature field's value would be, and REFUSES on use.

    Falsey, like `AbsentResolution`, so a consumer that wants to CHECK writes
    ``if f.zscore:``. Every numeric use — ``float()``, a comparison, arithmetic,
    formatting — raises `FieldAbsent`. Equality with another `AbsentField` of
    the same source is True, so a frozen dataclass holding one still compares
    and hashes sensibly."""

    __slots__ = ("field", "source", "why")

    def __init__(self, field: str, source: str, why: str = ""):
        self.field, self.source, self.why = field, source, why

    def _refuse(self, *_a, **_k):
        raise FieldAbsent(self.field, self.source, self.why)

    def __bool__(self) -> bool:
        return False

    def __eq__(self, other) -> bool:
        return isinstance(other, AbsentField) and other.source == self.source

    def __hash__(self) -> int:
        # crc32, not hash(): str hashing is salted per process (S8, CL-134)
        import zlib
        return zlib.crc32(("AbsentField:" + self.source).encode("utf-8"))

    def __repr__(self) -> str:
        return f"AbsentField({self.field!r}, {self.source!r})"

    __float__ = __int__ = __index__ = _refuse
    __lt__ = __le__ = __gt__ = __ge__ = _refuse
    __add__ = __radd__ = __sub__ = __rsub__ = __mul__ = __rmul__ = _refuse
    __truediv__ = __rtruediv__ = __neg__ = __abs__ = __round__ = _refuse

    def __format__(self, spec: str) -> str:
        """A plain ``f"{x}"`` (a log line) shows the absence; a NUMERIC format
        (``f"{x:.2f}"``) is a use of the value and refuses."""
        if spec:
            self._refuse()
        return repr(self)
