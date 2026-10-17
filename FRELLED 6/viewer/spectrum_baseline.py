"""MIRIAD-compatible Hanning and robust polynomial baseline algorithms.

Adapted from MIRIAD mb­spect.for (polyfit), hann.for (nebk/rjs/bpw) and
wpfit.for (rjs, derived from A. H. Morris's NSWC Forsythe procedure).
MIRIAD is GPL-2.0-or-later, without warranty. Source notices and licence:
../work/miriad-reference/upstream/LICENSE and src/subs/{hann,wpfit}.for.
The compatibility arithmetic deliberately retains REAL (float32) rounding.
"""
import math
import re

import numpy as np

F = np.float32


def baseline_settings(order=None):
    """Legacy order adapter. String '-0' must survive parsing."""
    text = '' if order is None else str(order).strip()
    if not text:
        return dict(enabled=False, degree=0, subtract_for_display=False)
    if not re.fullmatch(r'[+-]?\d+', text) or abs(int(text)) > 10:
        raise ValueError('Baseline order must be an integer from -10 to 10.')
    return dict(enabled=True, degree=abs(int(text)), subtract_for_display=text.startswith('-'))


def hanning_coefficients(length):
    if isinstance(length, bool) or int(length) != length or not 0 <= length <= 15:
        raise ValueError('Hanning length must be an integer from 0 to 15.')
    length = int(length)
    length = 1 if length <= 2 else length + (length % 2 == 0)
    # Exact binomials give the same integer coefficients as HCOEFFS/BICO
    # throughout mb­spect's supported 1..15 range.
    coefficients = np.array([math.comb(length-1, k) for k in range(length)], dtype=F)
    return coefficients / np.sum(coefficients, dtype=F)


def hanning(values, coefficients):
    values = np.asarray(values, dtype=F)
    half = len(coefficients)//2
    if len(values) <= half:
        raise ValueError('Too few selected channels for this Hanning length.')
    padded = np.pad(values, half, mode='edge')
    result = np.zeros_like(values)
    for j, coefficient in enumerate(coefficients):
        result += coefficient * padded[j:j+len(values)]
    return result


def wpfit(x, y, weight, degree):
    """Forsythe recurrence, including MIRIAD's mixed REAL/DOUBLE operations.

    Return ordinary powers-of-x coefficients and weighted residual norm.
    The norm uses the recurrence evaluation, as WPFIT does, rather than
    re-evaluating the converted coefficients (important at high degrees).
    """
    x, y, w = (np.asarray(v, dtype=F) for v in (x, y, weight))
    if not 1 <= degree <= 10 or np.count_nonzero(w > 0) <= degree or np.any(w < 0):
        raise ValueError('Insufficient samples or invalid weights for polynomial fit.')
    good = x[w > 0]
    if good.max() == good.min():
        raise ValueError('Baseline coordinates have no span.')
    zb = F(2) / (good.max()-good.min())
    za = -good.min()*zb-F(1)
    z = za+zb*x
    a = np.zeros(degree+1, dtype=F)
    phi = np.zeros((2, degree+1), dtype=F)
    px = np.zeros((2, len(x)), dtype=F)
    lam = F(np.sum(w, dtype=np.float64))
    phi[0, 0] = F(1)/np.sqrt(lam)
    px[0] = phi[0, 0]
    alpha = F(np.sum(w*z, dtype=np.float64)/lam)
    a[0] = F(np.sum(w*y, dtype=np.float64)/lam)
    approximation = np.full(len(x), a[0], dtype=F)
    la, lb = 1, 0
    for m in range(1, degree+1):
        if m == 1:
            phi[1, 0], phi[1, 1] = -alpha*phi[0, 0], phi[0, 0]
            px[1] = (z-alpha)*phi[0, 0]
        else:
            c = F(0)
            for k in range(m):
                phi[la, k] = float(c)-float(alpha*phi[lb, k])-float(lam*phi[la, k])
                c = phi[lb, k]
            phi[la, m] = c
            px[la] = (z-alpha)*px[lb]-lam*px[la]
        c = w*px[la]*px[la]
        lam = F(np.sum(c, dtype=np.float64))
        if not np.isfinite(lam) or lam <= 0:
            raise ValueError('Singular polynomial baseline fit.')
        alpha = F(np.sum(c*z, dtype=np.float64)/lam)
        lam = np.sqrt(lam)
        phi[la, :m+1] /= lam
        px[la] /= lam
        c = F(np.sum(w*(y-approximation)*px[la], dtype=np.float64))
        a[:m+1] += c*phi[la, :m+1]
        approximation += c*px[la]
        la, lb = lb, la
    norm = F(np.sqrt(np.sum(w*(y-approximation)**2, dtype=np.float64)))
    a[0] += za*a[1]
    a[1] *= zb
    phi[0, 0], phi[0, 1] = za, zb
    for m in range(2, degree+1):
        c = F(0)
        for k in range(m):
            temp = phi[0, k]*zb
            phi[0, k] = phi[0, k]*za+c
            c = temp
        phi[0, m] = c
        a[:m] += a[m]*phi[0, :m]
        a[m] *= phi[0, m]
    if not np.isfinite(a).all() or not np.isfinite(norm):
        raise ValueError('Non-finite polynomial baseline fit.')
    return a, norm


def fit_baseline(coordinates, spectrum, degree, masks=()):
    """Five fits, each followed by irreversible two-sigma rejection.

    Mask endpoints remain eligible. The fifth fit is NOT repeated after its
    clipping step. Both fit membership and post-clipping membership are returned.
    """
    if isinstance(degree, bool) or int(degree) != degree or not 0 <= degree <= 10:
        raise ValueError('Baseline degree must be an integer from 0 to 10.')
    degree = int(degree)
    x, y = (np.asarray(v, dtype=F) for v in (coordinates, spectrum))
    if x.ndim != 1 or x.shape != y.shape or not np.isfinite([x, y]).all():
        raise ValueError('Baseline input must contain finite matching one-dimensional arrays.')
    eligible = np.ones(len(x), dtype=bool)
    for pair in masks:
        pair = np.asarray(pair, dtype=F)
        if pair.shape != (2,) or not np.isfinite(pair).all():
            raise ValueError('Each baseline mask needs two finite limits.')
        low, high = sorted(pair)
        eligible &= ~((x > low) & (x < high))
    weight = eligible.astype(F)
    passes = []
    for iteration in range(5):
        used = weight > 0
        npts = int(used.sum())
        if npts <= degree+1:
            raise ValueError(f'Insufficient baseline channels on pass {iteration+1}: '
                             f'{npts} remain for degree {degree} (need at least {degree+2}).')
        if degree:
            coefficients, norm = wpfit(x, y, weight, degree)
        else:
            # Preserve source accumulation order for the special constant fit.
            mean = F(0)
            for term in weight*y/F(npts):
                mean += term
            total = F(0)
            for term in weight*(y-mean)**2:
                total += term
            coefficients, norm = np.array([mean], dtype=F), np.sqrt(total)
        rms = norm/np.sqrt(F(npts-degree-1))
        if not np.isfinite(rms):
            raise ValueError('Non-finite polynomial baseline RMS.')
        evaluated = np.full(len(x), float(coefficients[0]))
        for j in range(1, len(coefficients)):
            evaluated += float(coefficients[j])*x.astype(np.float64)**j
        baseline = evaluated.astype(F)
        if not np.isfinite(baseline).all():
            raise ValueError('Non-finite evaluated baseline.')
        weight[used & (np.abs(y-baseline) > F(2)*rms)] = 0
        passes.append(dict(used=used.copy(), retained=(weight > 0).copy(),
                           coefficients=coefficients.copy(), rms=float(rms)))
    return dict(baseline=baseline, residual=y-baseline, eligible=eligible,
                fit_used=passes[-1]['used'], retained=weight > 0,
                coefficients=coefficients, rms=float(rms), passes=passes)
