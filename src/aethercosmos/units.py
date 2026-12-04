import math

from .errors import ValidationError

G = 6.67430e-11
AU = 149597870700
UNITS = {
    "m": ("length", 1.0), "km": ("length", 1000.0), "AU": ("length", float(AU)),
    "s": ("time", 1.0), "day": ("time", 86400.0), "yr": ("time", 31557600.0),
    "rad": ("angle", 1.0), "deg": ("angle", math.pi / 180),
    "m/s": ("speed", 1.0), "km/s": ("speed", 1000.0), "kg": ("mass", 1.0),
}


def number(value, path: str, lower=None, upper=None) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(path, "number", "expected real number")
    try:
        x = float(value)
    except OverflowError as exc:
        raise ValidationError(path, "range", "number exceeds float64") from exc
    if not math.isfinite(x) or (lower is not None and x < lower) or (
        upper is not None and x > upper
    ):
        raise ValidationError(path, "range", "outside finite numeric domain")
    return x


def convert(value: float, source: str, target: str) -> float:
    if not isinstance(source,str) or not isinstance(target,str) or source not in UNITS or target not in UNITS or UNITS[source][0] != UNITS[target][0]:
        raise ValidationError("unit", "dimension", "incompatible units")
    x = number(value, 'value')
    result = number(x * (UNITS[source][1] / UNITS[target][1]), 'result')
    if x != 0 and result == 0:
        raise ValidationError('unit','underflow','conversion loses nonzero magnitude')
    return result
