"""Exact monetary arithmetic on :class:`decimal.Decimal`.

Rules enforced here:

* Binary floating point (``float``) is never accepted as money.
* ``NaN``, ``Infinity``, exponent notation and thousands separators are rejected.
* Sums are computed in a context that *traps* inexact results, so a total can
  never be silently rounded, however large the inputs are.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from decimal import Context, Decimal, Inexact, InvalidOperation, Overflow, localcontext

# Wide enough for any realistic ledger; an operation that would need more
# digits raises instead of rounding.
_EXACT = Context(prec=80, traps=[Inexact, InvalidOperation, Overflow])

_AMOUNT_RE = re.compile(r"^[+-]?(?:\d{1,60})(?:\.\d{1,30})?$")
_CURRENCY_RE = re.compile(r"^[A-Z]{3}$")

ZERO = Decimal(0)

# Digits allowed before or after the decimal point. Far beyond any real amount, but it stops
# "1e999999999" (a few bytes of JSON) from expanding to a gigabyte when it is printed.
_MAX_DIGITS = 1000

#: ISO 4217 minor-unit exponents that differ from the default of 2.
#: Complete for the active codes with a minor unit other than 2 (checked on 2026-12-22 against
#: the ISO 4217 list one published with the npm package currency-codes 2.2.0).
ISO_4217_EXPONENTS: dict[str, int] = {
    "BHD": 3,
    "BIF": 0,
    "CLF": 4,
    "CLP": 0,
    "DJF": 0,
    "GNF": 0,
    "IQD": 3,
    "ISK": 0,
    "JOD": 3,
    "JPY": 0,
    "KMF": 0,
    "KRW": 0,
    "KWD": 3,
    "LYD": 3,
    "OMR": 3,
    "PYG": 0,
    "RWF": 0,
    "TND": 3,
    "UGX": 0,
    "UYI": 0,
    "UYW": 4,
    "VND": 0,
    "VUV": 0,
    "XAF": 0,
    "XOF": 0,
    "XPF": 0,
}

DEFAULT_EXPONENT = 2


class MoneyError(ValueError):
    """Raised when a value cannot be used as an exact monetary amount."""


def parse_amount(value: object) -> Decimal:
    """Convert ``value`` to a finite :class:`Decimal` without any loss.

    Accepts ``Decimal``, ``int`` (not ``bool``) and plain decimal strings such
    as ``"-1250.75"``. Rejects ``float``, ``bool``, ``NaN``, ``Infinity``,
    exponent notation and anything else.
    """
    if isinstance(value, bool):
        raise MoneyError("boolean is not a monetary amount")
    if isinstance(value, float):
        raise MoneyError("binary floating point is not allowed for money; use a decimal string")
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise MoneyError("amount must be finite")
        exponent = value.as_tuple().exponent
        if max(value.adjusted(), abs(int(exponent))) > _MAX_DIGITS:
            raise MoneyError(f"amount has more than {_MAX_DIGITS} digits")
        return value
    if isinstance(value, int):
        return parse_amount(Decimal(value))
    if isinstance(value, str):
        text = value.strip()
        if not _AMOUNT_RE.fullmatch(text):
            raise MoneyError("amount must be a plain decimal string like '123.45'")
        return Decimal(text)
    raise MoneyError(f"unsupported amount type: {type(value).__name__}")


def is_valid_currency(code: object) -> bool:
    """Return True if ``code`` looks like an ISO 4217 alphabetic code."""
    return isinstance(code, str) and bool(_CURRENCY_RE.fullmatch(code))


def currency_exponent(currency: str, overrides: dict[str, int] | None = None) -> int:
    """Number of minor-unit digits allowed for ``currency``."""
    if overrides and currency in overrides:
        return overrides[currency]
    return ISO_4217_EXPONENTS.get(currency, DEFAULT_EXPONENT)


def decimal_places(amount: Decimal) -> int:
    """Significant decimal places of ``amount`` (trailing zeros ignored).

    Read from the decimal representation (sign, digits, exponent): no
    arithmetic, no rounding and no context, so any finite value works,
    whatever its size or the current decimal context.
    """
    parts = amount.as_tuple()
    exponent = parts.exponent
    if not isinstance(exponent, int):
        raise MoneyError("amount must be finite")
    if amount.is_zero():
        return 0
    # Non-zero, so a non-zero digit exists; trailing zeros are not decimals.
    trailing = next(i for i, digit in enumerate(reversed(parts.digits)) if digit)
    return max(0, -exponent - trailing)


def exceeds_precision(amount: Decimal, exponent: int) -> bool:
    """True if ``amount`` cannot be represented with ``exponent`` decimal places.

    ``10.500`` with exponent 2 is fine (it equals ``10.50``); ``10.505`` is not.
    """
    return decimal_places(amount) > exponent


def exact_sum(values: Iterable[Decimal]) -> Decimal:
    """Sum decimals exactly; raise :class:`MoneyError` rather than round."""
    total = ZERO
    with localcontext(_EXACT):
        try:
            for value in values:
                total = total + value
        except (Inexact, InvalidOperation, Overflow) as exc:
            raise MoneyError("sum cannot be computed exactly") from exc
    return total


def exact_sub(left: Decimal, right: Decimal) -> Decimal:
    """Subtract exactly; raise :class:`MoneyError` rather than round."""
    with localcontext(_EXACT):
        try:
            return left - right
        except (Inexact, InvalidOperation, Overflow) as exc:
            raise MoneyError("difference cannot be computed exactly") from exc


def fmt(amount: Decimal | None) -> str | None:
    """Canonical string form for evidence (no exponent notation)."""
    if amount is None:
        return None
    if amount.is_zero():
        amount = amount.copy_abs()  # never report "-0" or "-0.00"
    return format(amount, "f")
