# Spectral measurements and position fitting — Stage 10 M3

Complete and accepted by Rhys on 7 October 2026. He confirms matching spectral
and position/beam measurements, conditional on warning-path terminal diagnostics,
now implemented and checked. [Roadmap](../../docs/MIRIAD_ROADMAP.md),
[M2 extraction](SPECTRAL_EXTRACTION.md), [reference audit](MIRIAD_REFERENCE_AUDIT.md),
[runnable examples](../work/spectral-measurements/examples/README.md).

## Implementation and interface

`viewer/spectrum_measurements.py` implements the supplied task's `vmom` and
`rbmom`. `spectrum_position.py` implements `pfit`, `mbgauss`, the `lsqfit` settings
and covariance calculation, with explicit acceptance guards. They are connected
through `spectrum_science.py` and the existing standalone `spectrum_worker.py`.
No Blender execution, UI changes, plotting or AGES formatting is included.

New native `SpectrumRequest` fields:

| Field | Default | Meaning |
| --- | --- | --- |
| `measure` | `true` | Calculate spectral measurements |
| `profile` | `null` | Pair of bounds in the selected coordinate units. Null or `[0,0]` uses the selected spectrum |
| `clip` | `[0,0]` | Exclude intensities inside this range from moments and mean S/N |
| `position_fit` | `false` | Fit the profile-derived map before extraction |
| `position_tolerance` | `3` | Maximum radial displacement in original spatial pixels |
| `position_max_evaluations` | `1600` | Legacy solver evaluation limit. Lower values are useful for failure tests |

The legacy adapter now honours `options=measure,posfit`, `profile` and `clip`.
A single clip number becomes `[-abs(value),abs(value)]`. No `measure` option means
no measurements in legacy requests. Derivatives and cube outputs remain rejected.

`SpectrumResult` adds `measurements`, `position_fit` and `position_map`.
The worker writes `measurements.json` alongside the existing `spectrum.txt`,
`metadata.json`, `diagnostics.npz`, `request.json` and `status.json`. Metadata also
contains both measurement dictionaries. The NPZ includes the raw position map.
Schema version is now 2. These are diagnostic products, not M4 AGES logs.

Batch requests have a `regions` list of complete request objects, each optionally
containing a `name`. The worker uses numbered directories, preserving names in
the batch status. A rejected fit stops that region before extraction and produces
failed status with initial/attempted positions, displacement and rejection reason.
The terminal-only diagnostic exception described below does not accept the fit.
Other regions continue. Any failure produces a nonzero process exit and batch
`partial_failure`. Consumers must check status before reading products. Existing
output directories are refused. A disk-write failure can leave partial files.

## Measurement arithmetic and unavailable values

Measurements always use the baseline-subtracted spectrum. Changing the display
baseline toggle does not change them. Profile bounds are sorted and select
strictly interior samples. Baseline masks do not remove measurement samples.
Intensity clipping applies to moments and mean S/N, not extrema or width searches.

Extrema include their coordinates. RMS is the final clipped baseline-fit RMS,
not scatter across the source profile. Without a fitted baseline it is null.
A zero fitted RMS is retained, but S/N is null. Peak and mean S/N retain the
source's signed arithmetic, including negative peak S/N in M33TestOne.

Ordinary moments use the source's first-channel spacing convention and subsequent
absolute adjacent spacings. The first moment is the weighted centre. The second
is dispersion, retaining a negative sign when the weighted variance is negative.
Zero integral gives zero centre/dispersion as in the task.

Robust moments make five minimum-mean-absolute-deviation passes with the original
three-point parabolic interpolation and strict 2.5-deviation clipping. Mixed REAL
and DOUBLE arithmetic and one-based interpolation indices are retained. If a
later pass retains fewer than three samples, its last completed result is kept,
matching the source return. Pass diagnostics record sample counts and moments.

Both width algorithms report independent 20% and 50% availability, crossings,
widths, centres and signed intensity levels. Maximising searches inward from the
profile edges. Minimising searches outward from the selected peak. The source's
emission/absorption choice is retained. Missing brackets, empty profiles, too few
samples, edge minima, zero robust integrals and singular interpolation explicitly
report unavailable values and reasons. They never read the source's possible
zero/out-of-range array indices. Future AGES formatting can map availability to
legacy messages without fabricating zero measurements in the numerical result.

## Position fit and safeguards

The position map sums valid raw channels within the profile-derived channel
limits, before smoothing, normalization or baseline subtraction. Its footprint
is the original clipped extraction rectangle. Invalid voxels contribute zero,
including fully flagged map pixels, matching `pfit`. An entirely invalid or
spatially constant map is rejected.

Initialization uses the centre map pixel, integer centre coordinates, beam/pixel
width ratios (two pixels when no beam is available), header BPA and zero offset.
The seven parameters are amplitude, local one-based x/y, major/minor FWHM, angle
in degrees and constant offset. The Gaussian includes the original x-axis sign
and mixed-precision trigonometry. At exponent >=70, the port uses the limiting
constant: the supplied callback leaves this buffer element unassigned. This
deliberately avoids carrying undefined memory into a fit.

SciPy's MINPACK LMDIF uses `epsfcn=1e-3`, `ftol=xtol=1e-6`, `gtol=0`, `factor=100`,
internal parameter scaling and `maxfev=200*(7+1)`. Only solver statuses 1–3 count
as convergence, following `lsqfit`. The callback casts parameters/residuals to
REAL. The solver itself uses double precision, unlike the retrieved single-real
NSWC implementation. This is an identified numerical implementation difference,
not a claim of bit-identical execution.

Covariance is recomputed using the source's forward finite differences, REAL
products, DOUBLE sums and `(m-n)/sum(residual**2)` normalization. The REAL normal
matrix is inverted with NumPy in double precision and rounded back to REAL,
rather than transcribing KROUT. Singular/nonpositive covariance, invalid errors,
non-convergence, non-finite outputs, nonpositive widths, positions outside the
original extraction rectangle/image, displacement above the radial tolerance,
and either positional uncertainty above one pixel are rejected. The last rule
replaces the task's large-error fallback with failure, as agreed. No fallback
becomes a successful production result. A later user-requested terminal diagnostic
retry is described below.

Accepted positions change the Point beam weights within the original footprint.
Sum and Average extraction do not depend on the fitted centre. Physical fit
results include peak/offset and uncertainties, total beam-normalized integrated
flux, sky coordinates, positional errors, major/minor dimensions and errors,
and angle/error. Native header spectral increments scale map amplitude and
offset, irrespective of the spectrum's selected coordinate convention. A native
frequency map therefore retains the legacy GHz scale, labelled in diagnostics.

Fits require unrotated spatial axes, while extraction without fitting retains
M2's rotated-grid support. Arbitrary 4D, skewed/coupled/tabular WCS and the other
M2 limitations remain. Spectral-first and singleton axes are supported. The
spectral-first branch uses the same positional standard-deviation conversion as
spectral-last: the source takes an extra square root in that branch. This
deliberate correction is tested by axis permutation. Improved initialization,
bounded fitting and statistical weak-source acceptance remain M7 work.

## Validation performed

- **173 M2 checks** still pass, with the adapter check updated to expect posfit
  support. These cover extraction, coordinate conventions, FITS axes/units,
  smoothing, baselines and the worker lifecycle.
- **141 M3 checks** pass in `tools/check_spectrum_measurements.py`: independently
  planted moments and positions, absorption/reversed coordinates, both width
  algorithms, missing/unavailable measurements, fitted sizes/angle, covariance
  validity, strict profile/clip limits, flags, clipped edges, conventions, axis
  permutations, spectral scaling, Point versus Sum/Average, baseline display
  independence, degenerate/noise-only/non-convergent fits, radial guards and a
  real batch worker process continuing after failure.
- `tools/check_measurement_references.py` verifies all **eight original fixture
  hashes**, five usable examples and mandatory rejection of pathological M33.
  Virgo FITS now resides in `MiriadReference/Comparisons/`; the hash is unchanged.
  Spectral extrema, moments, robust moments, S/N, RMS, widths, centres, baseline
  counts, available/unavailable results and fitted parameters/errors pass budgets
  based on printed half-units plus eight REAL epsilons. Sky coordinates use the
  printed sexagesimal precision. No blanket percentage tolerance is used.
- Across the five usable spectra, maximum intensity differences are
  **0.000104–0.000361% of reference peak**. The newly position-fitted Virgo Point
  case is **0.000104%**. Its sky-coordinate differences are 0.04395 arcsec in RA
  coordinate and 0.00161 arcsec in declination, both below the printed precision.
  Its major-axis difference is 0.000577 arcsec, just beyond pure print rounding
  but within the stated REAL arithmetic budget. No further solver refinement
  was needed to meet these numerical checks.
- M33TestTwo's attempted displacement is **125.60 pixels** with an invalid
  negative width and a position outside the footprint. Production rejects it.
  Its pathological fit is not expected to reproduce the historical runaway
  parameters or fallback spectrum.

Detailed evidence: [reference comparisons](../work/spectral-measurements/references/summary.json)
and [synthetic checks](../work/spectral-measurements/synthetic/checks.json).
Three example worker runs include two accepted Virgo cases and rejected M33.
The prepared real-data batch was also executed: M33 failed first without a
spectrum, then both Virgo regions completed with spectra and measurements.
No MIRIAD executable ran, dependencies were not installed, and no supplied data,
legacy source, master blend or user preferences were changed. Historical binary
versions remain unknown. Numerical checks are agent validation; M3 user
acceptance was subsequently given with the reporting condition below.

## Accepted follow-up: terminal failure diagnostics

Rhys confirmed agreement of spectral and position/beam measurements, deferring
manual sexagesimal position checks to M4. His `MbspectFailExample.txt` illustrates
the legacy large-position-error warning: the task prints attempted parameters,
reverts to input coordinates and measures the spectrum. He requested that this
output also be available in Python, while retaining hard warning-only failures.

`spectrum_terminal.py` now prints readable mb­spect-style parameter/measurement
sections, including sexagesimal RA/Dec, for successful analyses. For a rejected
fit, the worker prints available attempted parameters with a rejected label.
Only a converged fit with finite parameters, valid positive uncertainties and
either position error above one pixel enables the separate diagnostic retry.
It extracts at the original requested position with position fitting disabled,
then prints baseline statistics and spectral measurements. Non-convergence,
invalid covariance, and other guard-only failures do not trigger this retry.

The region still exits nonzero with failed status. There is no saved fallback
`spectrum.txt`, `measurements.json` or AGES product. `failure-diagnostics.txt`
preserves terminal output, while `status.json` records clearly labelled
`diagnostic_fallback` measurements and their input-coordinate basis. Batch
processing continues after both failure classes. A failure in the diagnostic
retry is reported without hiding the original rejection.

**32 additional checks passed**, together with reruns of all 141 M3 and 173 M2
checks. M33's printed fallback RMS, baseline sample count, extrema, S/N and both
moment sets exactly match the supplied terminal example and immutable fixture.
All four width-unavailable messages are present. Tests verify warning-only hard
failure, no success-shaped files, diagnostic JSON/text, batch continuation and
sexagesimal formatting. The accepted Virgo position prints `12:48:22.60`,
`+08:29:18.14`, matching its reference log. The rejected runaway-fit parameters
remain solver-dependent, so no agreement is claimed for those invalid values.

See [new M33 terminal output](../work/spectral-measurements/examples/03_M33TestTwo/terminal-diagnostics-result/failure-diagnostics.txt)
and [reporting checks](../work/spectral-measurements/failure-reporting/checks.json).
Exact AGES file layout/precision remains M4. This terminal formatter is not a
replacement for that milestone.
