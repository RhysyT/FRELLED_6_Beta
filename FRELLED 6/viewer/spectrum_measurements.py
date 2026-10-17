"""MIRIAD vmom/rbmom measurements, independent of Blender and plotting.

Derived from the supplied mb­spect.for, GPL-2.0-or-later, without warranty.
Reference sources and notices are in work/miriad-reference/upstream/.
Undefined legacy array accesses/divisions become explicit unavailable results.
"""
import numpy as np

F = np.float32


def limits_pair(value, label, default=None):
    if value is None:
        return default
    pair = np.asarray(value, dtype=F)
    if pair.shape != (2,) or not np.isfinite(pair).all():
        raise ValueError(f'{label} needs two finite limits.')
    return tuple(sorted(pair))


def unavailable(reason):
    return dict(available=False, reason=reason)


def _deltas(x):
    return np.r_[abs(x[1]-x[0]), np.abs(np.diff(x))].astype(F)


def robust_moments(x, y, clip):
    """Five passes of minimum mean absolute deviation and 2.5-MAD clipping.

    Preserve REAL accumulation and the one-based parabolic interpolation.
    When a later pass has <3 samples, the source returns its last complete fit.
    """
    x, y = x.copy(), y.copy()
    history = []
    result = unavailable('Fewer than three profile samples.')
    for iteration in range(5):
        if len(x) < 3:
            break
        keep = (y < clip[0]) | (y > clip[1])
        flux = y*_deltas(x)
        total = float(np.sum(flux[keep], dtype=np.float64))
        if total == 0:
            return unavailable('Zero clipped profile integral.')
        # Each individual numerator product is REAL, division by vmom0 is
        # DOUBLE, assignment to tmp/f(k) rounds back to REAL each iteration.
        deviations = np.zeros(len(x), dtype=F)
        for i in np.flatnonzero(keep):
            term = flux[i]*np.abs(x[i]-x)
            deviations = (deviations.astype(float)+term.astype(float)/total).astype(F)
        best = float(abs(x[-1]-x[0]))
        centre = 0
        for j, value in enumerate(deviations):
            if value < best:
                best, centre = float(value), j
        if centre == 0 or centre == len(x)-1:
            return unavailable('Robust minimum is at a profile edge.')
        f1, f2, f3 = deviations[centre-1:centre+2]
        c = (f3-F(2)*f2+f1)/F(2)
        b = (f3-f1-F(4)*c*F(centre+1))/F(2)
        a = f2-b*F(centre+1)-c*F(centre+1)**2
        if c == 0:
            return unavailable('Robust interpolation has zero curvature.')
        xv = -F(.5)*b/c
        if not np.isfinite(xv):
            return unavailable('Non-finite robust interpolation.')
        index = int(xv)-1
        if not 0 <= index < len(x)-1:
            return unavailable('Robust interpolation is outside the profile.')
        location = F(x[index]+(xv-F(int(xv)))*(x[index+1]-x[index]))
        deviation = F(a+b*xv+c*xv**2)
        if not np.isfinite([location, deviation]).all():
            return unavailable('Non-finite robust moments.')
        result = dict(available=True, integral=total, centre=float(location),
                      dispersion=float(deviation))
        lo, hi = F(float(location)-2.5*abs(float(deviation))), F(float(location)+2.5*abs(float(deviation)))
        selected = (x > lo) & (x < hi)
        history.append(dict(pass_number=iteration+1, samples=len(x), retained=int(selected.sum()), **result))
        x, y = x[selected], y[selected]
    return dict(result, passes=history)


def _width(x, y, peak_index, peak, sign, fraction, maximise):
    level = peak/F(2 if fraction == 50 else 5)
    signed = sign*y
    left = right = None
    if maximise:
        for i in range(1, len(x)):
            if signed[i] > level:
                left = (i-1, i)
                break
        for i in range(len(x)-2, -1, -1):
            if signed[i] > level:
                right = (i+1, i)
                break
    else:
        for i in range(peak_index-1, -1, -1):
            if signed[i] < level:
                left = (i, i+1)
                break
        for i in range(peak_index+1, len(x)):
            if signed[i] < level:
                right = (i, i-1)
                break
    crossings = []
    for pair in (left, right):
        if pair is None:
            return unavailable('No pair of threshold crossings within the profile.')
        outside, inside = pair
        if signed[outside] > level or signed[inside] < level or signed[inside] == signed[outside]:
            return unavailable('Profile edge does not bracket the threshold.')
        value = (level-signed[inside])*(x[inside]-x[outside])/(signed[inside]-signed[outside])+x[inside]
        crossings.append(value)
    return dict(available=True, crossings=[float(v) for v in crossings],
                centre=float((crossings[0]+crossings[1])/F(2)),
                width=float(abs(crossings[0]-crossings[1])),
                level=float(sign*level), bracket_indices=[list(left), list(right)])


def measure_spectrum(coordinates, residual, profile=None, clip=(0., 0.), rms=None):
    """Measure baseline-subtracted REAL samples in the strict profile interior.

    RMS is the final clipped baseline RMS, as in mb­spect. No baseline means
    unavailable RMS/SNR, rather than substituting the scatter of the line itself.
    """
    profile = limits_pair(profile, 'Profile')
    clip = limits_pair(clip, 'Clip', (F(0), F(0)))
    x, y = np.asarray(coordinates, dtype=F), np.asarray(residual, dtype=F)
    if x.ndim != 1 or y.shape != x.shape or not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError('Measurements require matching finite one-dimensional arrays.')
    selected = np.ones(len(x), dtype=bool)
    if profile is not None and profile != (0, 0):
        selected = (x > profile[0]) & (x < profile[1])
    indices = np.flatnonzero(selected)
    x, y = x[selected], y[selected]
    result = dict(available=bool(len(x)), profile_indices=indices.tolist(), samples=len(x),
                  clip=[float(v) for v in clip], rms=None, peak_snr=None, mean_snr=None)
    if len(x) == 0:
        result['reason'] = 'No spectral points selected.'
        return result
    imax, imin = int(np.argmax(y)), int(np.argmin(y))
    result.update(maximum=dict(value=float(y[imax]), coordinate=float(x[imax])),
                  minimum=dict(value=float(y[imin]), coordinate=float(x[imin])))
    if rms is not None and np.isfinite(rms) and rms >= 0:
        result['rms'] = float(rms)
        if rms > 0:
            result['peak_snr'] = float(y[imax]/F(rms))
    if len(x) < 2:
        result.update(moments=unavailable('Fewer than two profile samples.'),
                      robust_moments=unavailable('Fewer than three profile samples.'))
    else:
        delta = _deltas(x).astype(float)
        keep = (y < clip[0]) | (y > clip[1])
        integral = float(np.sum(y[keep].astype(float)*delta[keep]))
        # x*y is REAL before multiplication by DOUBLE delta in vmom.
        centre = float(np.sum((x[keep]*y[keep]).astype(float)*delta[keep])/integral) if integral else 0.
        variance = float(np.sum((x[keep].astype(float)-centre)**2*y[keep]*delta[keep])/integral) if integral else 0.
        result['moments'] = dict(available=True, integral=integral, centre=centre,
                                dispersion=float(np.copysign(np.sqrt(abs(variance)), variance)))
        result['robust_moments'] = robust_moments(x, y, clip)
        if result['rms'] is not None and result['rms'] > 0:
            mean = F(np.sum(y[keep]/F(len(x)), dtype=np.float64))
            result['mean_snr'] = float(mean/F(rms))
    sign, peak_index, peak = (F(1), imax, y[imax]) if abs(F(2)*y[imax]) > abs(y[imin]) else (F(-1), imin, abs(y[imin]))
    result['line_sign'] = int(sign)
    result['widths'] = {mode: {str(f): _width(x, y, peak_index, peak, sign, f, maximise)
                              for f in (20, 50)}
                        for mode, maximise in (('maximised', True), ('minimised', False))}
    return result
