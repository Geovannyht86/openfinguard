from decimal import (
    Clamped,
    Context,
    Decimal,
    Inexact,
    InvalidOperation,
    Overflow,
    Rounded,
    Subnormal,
    Underflow,
    localcontext,
)

import pytest
from hypothesis import given
from hypothesis import strategies as st

from openfinguard.money import (
    MoneyError,
    currency_exponent,
    decimal_places,
    exact_sub,
    exact_sum,
    exceeds_precision,
    fmt,
    is_valid_currency,
    parse_amount,
)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("0", Decimal(0)),
        ("12.50", Decimal("12.50")),
        ("-0.01", Decimal("-0.01")),
        ("+7", Decimal(7)),
        (" 3.10 ", Decimal("3.10")),
        (42, Decimal(42)),
        (Decimal("1.005"), Decimal("1.005")),
    ],
)
def test_parse_amount_accepts_exact_values(raw, expected):
    assert parse_amount(raw) == expected


@pytest.mark.parametrize(
    "raw",
    [
        0.1,
        True,
        False,
        "1e5",
        "NaN",
        "Infinity",
        "1,000.00",
        "1_000",
        "",
        ".5",
        "5.",
        "abc",
        Decimal("NaN"),
        Decimal("Infinity"),
        None,
        [1],
        "0x10",
    ],
)
def test_parse_amount_rejects_inexact_or_ambiguous_values(raw):
    with pytest.raises(MoneyError):
        parse_amount(raw)


def test_float_is_rejected_with_actionable_message():
    with pytest.raises(MoneyError) as info:
        parse_amount(0.1)
    assert str(info.value) == (
        "binary floating point is not allowed for money; use a decimal string"
    )


@pytest.mark.parametrize(
    ("currency", "exponent"),
    [("USD", 2), ("EUR", 2), ("COP", 2), ("JPY", 0), ("KRW", 0), ("KWD", 3), ("CLF", 4)],
)
def test_iso_4217_exponents(currency, exponent):
    assert currency_exponent(currency) == exponent


def test_exponent_override_wins():
    assert currency_exponent("USD", {"USD": 4}) == 4
    assert currency_exponent("XTS", {"USD": 4}) == 2


@pytest.mark.parametrize(
    ("amount", "places"),
    [("10", 0), ("10.50", 1), ("10.500", 1), ("10.505", 3), ("0", 0), ("0.000", 0), ("1E+3", 0)],
)
def test_decimal_places_ignores_trailing_zeros(amount, places):
    assert decimal_places(Decimal(amount)) == places


@pytest.mark.parametrize(
    ("amount", "exponent", "exceeds"),
    [
        ("10.50", 2, False),
        ("10.500", 2, False),
        ("10.505", 2, True),
        ("100", 0, False),
        ("100.5", 0, True),
        ("1.0001", 3, True),
        ("1.001", 3, False),
    ],
)
def test_exceeds_precision(amount, exponent, exceeds):
    assert exceeds_precision(Decimal(amount), exponent) is exceeds


def test_decimal_places_rejects_non_finite():
    with pytest.raises(MoneyError, match=r"^amount must be finite$"):
        decimal_places(Decimal("NaN"))


@pytest.mark.parametrize("code", ["USD", "COP", "XTS"])
def test_valid_currency(code):
    assert is_valid_currency(code)


@pytest.mark.parametrize("code", ["usd", "US", "USDT", "", None, 840, "U$D"])
def test_invalid_currency(code):
    assert not is_valid_currency(code)


def test_exact_sum_does_not_round_beyond_default_context_precision():
    # The default decimal context has 28 digits and would silently round this.
    big = Decimal("1" + "0" * 40)
    assert exact_sum([big, Decimal("0.01")]) == Decimal("1" + "0" * 40 + ".01")
    assert big + Decimal("0.01") != Decimal("1" + "0" * 40 + ".01")  # proves the hazard is real


def test_exact_sum_refuses_to_round():
    with pytest.raises(MoneyError):
        exact_sum([Decimal("1" + "0" * 90), Decimal("0.1")])


def test_exact_sub_refuses_to_round():
    with pytest.raises(MoneyError):
        exact_sub(Decimal("1" + "0" * 90), Decimal("0.1"))


def test_exact_sum_of_nothing_is_zero():
    assert exact_sum([]) == 0


def test_fmt_never_uses_exponent_notation():
    assert fmt(Decimal("1E+3")) == "1000"
    assert fmt(Decimal("0.0000001")) == "0.0000001"
    assert fmt(None) is None


money = st.decimals(
    min_value=Decimal("-1e15"),
    max_value=Decimal("1e15"),
    places=2,
    allow_nan=False,
    allow_infinity=False,
)


@given(st.lists(money, max_size=50))
def test_exact_sum_is_order_independent(values):
    assert exact_sum(values) == exact_sum(list(reversed(values)))


@given(st.lists(money, max_size=50), money)
def test_exact_sum_and_sub_are_inverse(values, extra):
    assert exact_sub(exact_sum([*values, extra]), extra) == exact_sum(values)


@given(money)
def test_parse_roundtrips_canonical_string(value):
    assert parse_amount(fmt(value)) == value


@given(money)
def test_two_decimal_amounts_fit_two_places(value):
    assert not exceeds_precision(value, 2)


@pytest.mark.parametrize(
    ("raw", "message"),
    [
        (True, "boolean is not a monetary amount"),
        (Decimal("NaN"), "amount must be finite"),
        ("1e5", "amount must be a plain decimal string like '123.45'"),
        (b"1", "unsupported amount type: bytes"),
    ],
)
def test_parse_amount_error_messages(raw, message):
    with pytest.raises(MoneyError) as info:
        parse_amount(raw)
    assert str(info.value) == message


def test_decimal_places_of_amounts_beyond_default_precision():
    # 40 integer digits plus 3 decimals: the default 28-digit context would round this.
    assert decimal_places(Decimal("1" * 40 + ".125")) == 3


def test_exact_arithmetic_error_messages():
    with pytest.raises(MoneyError, match=r"^sum cannot be computed exactly$"):
        exact_sum([Decimal("1" + "0" * 90), Decimal("0.1")])
    with pytest.raises(MoneyError, match=r"^difference cannot be computed exactly$"):
        exact_sub(Decimal("1" + "0" * 90), Decimal("0.1"))


def test_fmt_never_reports_negative_zero():
    assert fmt(Decimal("-0")) == "0"
    assert fmt(Decimal("-0.00")) == "0.00"


@pytest.mark.parametrize("raw", ["-0.000", "-0E+3", "-0E-8"])
def test_fmt_negative_zero_preserves_fixed_point_scale(raw):
    value = Decimal(raw)
    assert fmt(value) == format(value.copy_abs(), "f")


@pytest.mark.parametrize("raw", ["-123.4500", "123.4500", "-1E+3"])
def test_fmt_preserves_nonzero_sign_and_scale(raw):
    value = Decimal(raw)
    assert fmt(value) == format(value, "f")


def test_decimal_places_beyond_exact_arithmetic_context():
    assert decimal_places(Decimal("9" * 90 + ".12300")) == 3
    assert decimal_places(Decimal("0E-1000000")) == 0
    assert decimal_places(Decimal("1E-1000000")) == 1000000


# OFG-002-02: decimal_places reads the decimal representation; no context, no rounding.

_HOSTILE = Context(
    prec=1,
    Emin=-1,
    Emax=1,
    traps=[Inexact, Rounded, Overflow, Underflow, Clamped, InvalidOperation, Subnormal],
)


@pytest.mark.parametrize(
    ("raw", "places"),
    [
        ("1.2300", 2),  # trailing zeros
        ("100", 0),
        ("1E+5", 0),  # positive exponent
        ("10.00", 0),
        ("-0", 0),  # negative zero
        ("-0.000", 0),
        ("-0E-8", 0),
        ("-0E+8", 0),
        ("-12.340", 2),
        ("0.000000001", 9),
        ("9" * 81 + ".5", 1),  # coefficient above the 80-digit exact context
        ("1" * 60 + "." + "1" * 30, 30),  # widest string parse_amount accepts
        ("-" + "9" * 200 + "." + "0" * 199 + "1", 200),
        ("1" + "0" * 500 + "E-500", 0),  # 501-digit coefficient that is an integer
    ],
)
def test_decimal_places_exact_under_hostile_global_context(raw, places):
    with localcontext(_HOSTILE):
        assert decimal_places(Decimal(raw)) == places


@pytest.mark.parametrize(
    ("sign", "digits", "exponent", "places"),
    [
        (0, (1,), -999_999_999_999_999_999, 999_999_999_999_999_999),  # smallest exponent
        (0, (1,), -1_999_999_999_999_999_997, 1_999_999_999_999_999_997),  # Etiny
        (1, (0,), -999_999_999_999_999_999, 0),
        (0, (1, 0, 0), 999_999_999_999_999_997, 0),  # largest adjusted exponent
        (0, (5,) + (0,) * 100, -101, 1),
    ],
)
def test_decimal_places_extreme_exponents(sign, digits, exponent, places):
    value = Decimal((sign, digits, exponent))  # built outside the hostile context
    with localcontext(_HOSTILE):
        assert decimal_places(value) == places


def test_exceeds_precision_with_large_coefficient_does_not_raise():
    with localcontext(_HOSTILE):
        assert exceeds_precision(Decimal("9" * 85 + ".125"), 2)
        assert not exceeds_precision(Decimal("9" * 85 + ".120"), 2)


def test_decimal_places_does_not_touch_global_context():
    with localcontext(_HOSTILE) as ctx:
        decimal_places(Decimal("9" * 90 + ".123"))
        assert not any(ctx.flags.values())


@given(
    st.integers(min_value=-(10**120), max_value=10**120),
    st.integers(min_value=-400, max_value=400),
)
def test_decimal_places_matches_string_oracle(coefficient, exponent):
    value = Decimal(coefficient).scaleb(exponent, Context(prec=1000))
    text = format(value, "f")
    fraction = text.partition(".")[2].rstrip("0")
    with localcontext(_HOSTILE):
        assert decimal_places(value) == len(fraction)
