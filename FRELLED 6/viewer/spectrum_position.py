"""Legacy mb­spect Gaussian-plus-constant position fit with acceptance guards.

MIRIAD-derived algorithms are GPL-2.0-or-later, without warranty. See pinned
mb­spect/lsqfit/nswc sources and notices in work/miriad-reference/upstream/.
SciPy MINPACK LMDIF uses double solver arithmetic. The callback and covariance
finite differences retain MIRIAD REAL arithmetic and its explicit settings.
"""
import numpy as np
from scipy.optimize import leastsq

F = np.float32
PARAMETERS = ['amplitude', 'x', 'y', 'major_fwhm', 'minor_fwhm', 'angle_degrees', 'offset']


def json_finite(value):
    """Retain attempted diagnostics without emitting non-standard JSON NaN."""
    if isinstance(value, np.ndarray):
        return json_finite(value.tolist())
    if isinstance(value, dict):
        return {k: json_finite(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_finite(v) for v in value]
    if isinstance(value, (float, np.floating)):
        return float(value) if np.isfinite(value) else None
    if isinstance(value, np.integer):
        return int(value)
    return value


class PositionFitError(ValueError):
    def __init__(self, reason, diagnostics):
        self.diagnostics = json_finite(dict(diagnostics, accepted=False, reason=reason))
        super().__init__('Position fit rejected: '+reason)


def legacy_warning_fallback(diagnostics):
    """Only pfit's converged, large-position-error warning permits diagnostics.

    Never use this predicate to accept a fit or produce a successful result.
    Non-convergence and unavailable/invalid covariance are hard failures.
    """
    p = np.asarray(diagnostics.get('parameters'), dtype=float)
    errors = np.asarray(diagnostics.get('uncertainties'), dtype=float)
    return bool(diagnostics.get('solver_status') in (1, 2, 3)
                and p.shape == (7,) and np.isfinite(p).all()
                and errors.shape == (7,) and np.isfinite(errors).all()
                and np.all(errors > 0) and np.any(errors[1:3] > 1))


def gaussian(parameters, x, y):
    p = np.asarray(parameters, dtype=F)
    xx, yy = -(x-p[1]).astype(float), (y-p[2]).astype(float)
    angle = float(p[5])*np.pi/180
    xp = xx*np.sin(angle)+yy*np.cos(angle)
    yp = -xx*np.cos(angle)+yy*np.sin(angle)
    with np.errstate(over='ignore', divide='ignore', invalid='ignore'):
        exponent = 4*np.log(2)*(xp*xp/float(p[3])**2+yp*yp/float(p[4])**2)
        # The source leaves fvec unassigned at t>=70. Use the mathematical
        # limiting constant here, never stale/uninitialised buffer contents.
        return p[6]+p[0]*np.where(exponent < 70, np.exp(-exponent), 0).astype(F)


def validate_fit(diagnostics, low, high, tolerance):
    """Reject unsafe attempts; never fall back to the original position."""
    def reject(reason):
        raise PositionFitError(reason, diagnostics)
    p = np.asarray(diagnostics['parameters'], dtype=float)
    attempted = np.asarray(diagnostics['attempted_position_zero_based'], dtype=float)
    initial = np.asarray(diagnostics['initial_position_zero_based'], dtype=float)
    diagnostics['displacement_pixels'] = float(np.linalg.norm(attempted-initial))
    if diagnostics['solver_status'] not in (1, 2, 3):
        reject('Non-convergence (solver status '+str(diagnostics['solver_status'])+').')
    if not np.isfinite(p).all() or not np.isfinite(attempted).all():
        reject('Non-finite fitted parameters or position.')
    if p[3] <= 0 or p[4] <= 0:
        reject('Nonpositive fitted Gaussian width.')
    errors = np.asarray(diagnostics.get('uncertainties'), dtype=float)
    if errors.shape != (7,) or not np.isfinite(errors).all() or np.any(errors <= 0):
        reject('Invalid fitted uncertainties or singular covariance.')
    if np.any(attempted < low) or np.any(attempted > high):
        reject('Attempted position is outside the image/extraction area.')
    if diagnostics['displacement_pixels'] > tolerance:
        reject(f'Displacement exceeds the {tolerance:g}-pixel radial tolerance.')
    if np.any(errors[1:3] > 1):
        reject('Position uncertainty exceeds one pixel (legacy large-error criterion).')
    diagnostics.update(accepted=True, reason=None)


def fit_position(block, initial_position, low, high, beam, scales, angle=0.,
                 tolerance=3., max_evaluations=1600):
    """Fit a raw channel-summed profile map in the original spatial footprint.

    Block has canonical (channel, y, x) axes. Invalid voxels contribute zero,
    including entirely flagged map pixels, matching pfit's initial zero map.
    """
    tolerance = float(tolerance)
    if not np.isfinite(tolerance) or tolerance < 0:
        raise ValueError('Position-fit tolerance must be finite and nonnegative.')
    if int(max_evaluations) != max_evaluations or max_evaluations < 1:
        raise ValueError('Position-fit evaluation limit must be a positive integer.')
    diagnostics = dict(initial_position_zero_based=list(initial_position),
                       attempted_position_zero_based=None, displacement_pixels=None,
                       tolerance_pixels=tolerance, parameter_names=PARAMETERS,
                       solver='SciPy MINPACK LMDIF with REAL callback',
                       scipy_version=__import__('scipy').__version__,
                       solver_settings=dict(epsfcn=.001, ftol=1e-6, xtol=1e-6,
                                            gtol=0., factor=100., maxfev=int(max_evaluations)))
    ny, nx = block.shape[1:]
    if nx*ny <= 7 or min(nx, ny) < 2:
        raise PositionFitError('Extraction area is too small for seven fit parameters.', diagnostics)
    if not np.isfinite(block).any():
        raise PositionFitError('No valid voxels in the profile map.', diagnostics)
    moment = np.zeros((ny, nx), dtype=F)
    for plane in block:
        moment += np.where(np.isfinite(plane), plane, F(0))
    if not np.isfinite(moment).all() or np.ptp(moment) == 0:
        raise PositionFitError('Profile map is non-finite or spatially constant.', diagnostics)
    major, minor = beam
    widths = [abs(major/scales[0]), abs(minor/scales[1])] if major > 0 and minor > 0 else [2., 2.]
    p0 = np.array([moment[ny//2, nx//2], nx//2+1, ny//2+1, *widths, angle, 0.], dtype=F)
    if not np.isfinite(p0).all():
        raise PositionFitError('Non-finite fit initialization.', diagnostics)
    yy, xx = np.indices(moment.shape, dtype=F)
    x, y, data = (a.T.ravel() for a in (xx+1, yy+1, moment))
    def residual(p):
        return data-gaussian(p, x, y)
    diagnostics['initial_parameters'] = p0.tolist()
    try:
        p, _, info, message, status = leastsq(residual, p0, full_output=True,
            epsfcn=.001, ftol=1e-6, xtol=1e-6, gtol=0., factor=100., maxfev=int(max_evaluations))
    except (ValueError, FloatingPointError) as exc:
        raise PositionFitError('Solver failed: '+str(exc), diagnostics) from exc
    p = p.astype(F)
    attempted = np.asarray(low, dtype=float)+p[1:3].astype(float)-1
    diagnostics.update(initial_parameters=p0.tolist(), parameters=p.tolist(),
                       attempted_position_zero_based=attempted.tolist(),
                       solver_status=int(status), solver_message=message,
                       evaluations=int(info['nfev']), uncertainties=None)
    covariance = np.full((7, 7), np.nan)
    if status in (1, 2, 3) and np.isfinite(p).all():
        fvec = residual(p)
        sumsq = np.sum(fvec*fvec, dtype=np.float64)
        diagnostics['map_rms'] = float(np.sqrt(sumsq/len(data)))
        jacobian = np.empty((len(data), 7), dtype=F)
        eps = np.sqrt(F(.001))
        for j in range(7):
            step = eps*abs(p[j])
            if step == 0:
                step = eps
            trial = p.copy()
            trial[j] += step
            jacobian[:, j] = (residual(trial)-fvec)/step
        if sumsq > 0 and np.isfinite(jacobian).all():
            normal = np.empty((7, 7), dtype=F)
            for i in range(7):
                for j in range(7):
                    normal[i, j] = np.sum(jacobian[:, i]*jacobian[:, j], dtype=np.float64)*(len(data)-7)/sumsq
            try:
                covariance = np.linalg.inv(normal.astype(float)).astype(F)
                diagonal = np.diag(covariance)
                if np.all(diagonal > 0) and np.linalg.eigvalsh(normal.astype(float))[0] > 0:
                    diagnostics['uncertainties'] = np.sqrt(diagonal).tolist()
            except np.linalg.LinAlgError:
                pass
    diagnostics['covariance'] = covariance.tolist()
    validate_fit(diagnostics, np.asarray(low), np.asarray(high), tolerance)
    return attempted, diagnostics, moment


def physical_parameters(diagnostics, sky, scales, beam, spectral_increment):
    """pfit's reported parameters and uncertainty conversions (not AGES text)."""
    p = np.asarray(diagnostics['parameters'], dtype=F).copy()
    error = np.asarray(diagnostics['uncertainties'], dtype=F).copy()
    sx, sy = scales
    radians = F(np.pi/180)
    increment = F(abs(spectral_increment))
    p[[0, 6]] *= increment
    angle = radians*p[5]
    p[3] *= np.sqrt((np.sin(angle)*sx)**2+(np.cos(angle)*sy)**2)*F(3600)/radians
    p[4] *= np.sqrt((np.cos(angle)*sx)**2+(np.sin(angle)*sy)**2)*F(3600)/radians
    if p[3] < p[4]:
        p[3], p[4] = p[4], p[3]
        error[3], error[4] = error[4], error[3]
        p[5] -= F(90)
    p[5] = F(np.arctan2(np.sin(radians*p[5]), np.cos(radians*p[5]))/radians)
    if p[5] > 90:
        p[5] -= F(180)
    elif p[5] < -90:
        p[5] += F(180)
    angle = radians*p[5]
    error[[0, 6]] *= increment
    error[1:3] *= np.asarray(scales)*F(3600)/radians
    error[3] *= np.sqrt((np.sin(angle)*sx)**2+(np.cos(angle)*sy)**2)*F(3600)/radians
    error[4] *= np.sqrt((np.cos(angle)*sx)**2+(np.sin(angle)*sy)**2)*F(3600)/radians
    coord = sky.all_pix2world([diagnostics['attempted_position_zero_based']], 0)[0]
    if not np.isfinite(p).all() or not np.isfinite(error).all() or not np.isfinite(coord).all():
        raise PositionFitError('Non-finite physical fit parameters or sky coordinates.', diagnostics)
    return json_finite(dict(peak=float(p[0]), peak_error=float(error[0]),
        integrated_flux=float(p[0]*p[3]*p[4]*(radians/F(3600))**2/(beam[0]*beam[1])) if min(beam) > 0 else None,
        sky_degrees=coord.tolist(), positional_errors_arcsec=error[1:3].tolist(),
        major_fwhm_arcsec=float(p[3]), minor_fwhm_arcsec=float(p[4]),
        major_error_arcsec=float(error[3]), minor_error_arcsec=float(error[4]),
        angle_degrees=float(p[5]), angle_error_degrees=float(error[5]),
        offset=float(p[6]), offset_error=float(error[6])))
