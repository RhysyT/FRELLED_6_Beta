"""Fixed-offset live transfers and their numerical reference."""
import math


def log_span(settings):
    a, b = settings['low'], settings['high']
    boost = abs(a) + 1e-10 if a <= 0 else 0.0
    start = a + boost
    if not all(math.isfinite(v) for v in (a, b, start)) or a >= b or start <= 0:
        raise ValueError('The logarithmic range is not representable; adjust the export bounds.')
    ratio = (b - a) / start
    span = math.log1p(ratio) if math.isfinite(ratio) else math.log(b + boost) - math.log(start)
    if not math.isfinite(span) or span <= 0:
        raise ValueError('The logarithmic range is not representable; adjust the export bounds.')
    return span


def coordinates(settings, low, high, logarithmic=None):
    a, b = settings['low'], settings['high']
    logarithmic = settings['log'] if logarithmic is None else logarithmic
    if not logarithmic:
        return (low-a)/(b-a), (high-a)/(b-a)
    boost = abs(a) + 1e-10 if a <= 0 else 0.0
    start = a + boost
    span = log_span(settings)
    return tuple(math.log1p((v-a)/start)/span for v in (low, high))


def convert(scalar, settings, logarithmic):
    import numpy as np
    s = np.clip(np.asarray(scalar, dtype=np.float64), 0, 1)
    if bool(settings['log']) == bool(logarithmic):
        return s
    span = log_span(settings)
    if settings['log']:
        return np.exp((s-1)*span) * (-np.expm1(-s*span)) / (-math.expm1(-span))
    if span <= 1:
        return np.log1p(s*math.expm1(span))/span
    # This form never constructs exp(span), even for extreme dynamic ranges.
    with np.errstate(divide='ignore'):
        t = (np.log(math.exp(-span)+s*(-math.expm1(-span)))+span)/span
    return np.where(s == 0, 0, np.where(s == 1, 1, t))


def remap(scalar, settings, low, high, logarithmic):
    import numpy as np
    lo, hi = coordinates(settings, low, high, logarithmic)
    if hi == lo:
        return np.zeros_like(scalar, dtype=float)
    return np.clip((convert(scalar, settings, logarithmic)-lo)/(hi-lo), 0, 1)

