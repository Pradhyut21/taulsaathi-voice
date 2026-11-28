from decimal import Decimal
from typing import TypedDict


class Calculation(TypedDict):
    net_g: int
    total_paise: int


def scaled(value: Decimal, multiplier: int, limit: int) -> int:
    if not value.is_finite() or value < 0:
        raise ValueError("Use a finite, non-negative value.")
    places = len(str(multiplier)) - 1
    if value.as_tuple().exponent < -places:
        raise ValueError("The value has too many decimal places.")
    converted = value * multiplier
    if converted > limit or converted != converted.to_integral_value():
        raise ValueError("The value is too large or has too many decimal places.")
    return int(converted)


def calculate(gross_g: int, tare_g: int, rate_paise_per_kg: int) -> Calculation:
    if not 0 <= tare_g < gross_g <= 10_000_000:
        raise ValueError("Container weight must be less than gross weight.")
    if not 0 < rate_paise_per_kg <= 1_000_000:
        raise ValueError("Rate must be between ₹0.01 and ₹10,000 per kilogram.")
    net_g = gross_g - tare_g
    paise, remainder = divmod(net_g * rate_paise_per_kg, 1000)
    return {"net_g": net_g, "total_paise": paise + int(remainder >= 500)}


def show_value(field: str, value: int | str) -> str:
    if isinstance(value, str):
        return value
    factor = 100 if field in {"rate", "total_paise"} else 1000
    whole, fraction = divmod(value, factor)
    digits = 2 if factor == 100 else 3
    return f"{whole}.{fraction:0{digits}d}".rstrip("0").rstrip(".")

