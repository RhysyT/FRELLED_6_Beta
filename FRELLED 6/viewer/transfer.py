"""Decode the stored encoding separately from live display transfers."""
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
    return (low-a)/(b-a), (high-a)/(b-a)


def display_parameters(low, high, logarithmic):
    if not logarithmic or low == high:
        return [0., 0., 0., 0.]
    lower, upper = sorted((low, high))
    # Evaluate lower+offset without cancellation when lower is negative.
    start = lower if lower > 0 else 1e-10
    ratio = (upper-lower)/start
    span = math.log1p(ratio) if math.isfinite(ratio) else math.log(upper-lower)-math.log(start)
    return [span, -math.expm1(-span), math.expm1(min(span,1.)), float(low>high)]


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
    q = np.clip((convert(scalar, settings, False)-lo)/(hi-lo), 0, 1)
    if not logarithmic:return q
    span, denominator, coefficient, reverse = display_parameters(low, high, True)
    forward = 1-q if reverse else q
    if span <= 1:
        result = np.log1p(forward*coefficient)/span
    else:
        result = (np.log(math.exp(-span)+forward*denominator)+span)/span
    result = np.where(forward==0,0,np.where(forward==1,1,result))
    return 1-result if reverse else result

