# Standalone spectral extraction — Stage 10 M2

Historical M2 scope below. [M3 measurements and position fitting](SPECTRAL_MEASUREMENTS.md)
are now implemented in the same worker, with additional JSON/NPZ results and
batch failure isolation. M3 is accepted by Rhys. Statements below that
position fitting/measurements are deferred describe the M2 boundary.

Complete and accepted by Rhys on 7 October 2026 after his visual and numerical
comparison of Python and original MIRIAD spectra. [Accepted scope](../../docs/MIRIAD_ROADMAP.md),
[reference audit](MIRIAD_REFERENCE_AUDIT.md),
[three runnable comparison cases](../work/spectral-extraction/examples/README.md).

## Implementation and use

- `viewer/spectrum_science.py`: `SpectrumRequest`, `SpectrumResult`, FITS reading,
  spectral coordinates, selection, spatial extraction and normalization.
- `viewer/spectrum_baseline.py`: Hanning smoothing, the mixed-precision Forsythe
  recurrence and the source task's robust baseline loop.
- `viewer/spectrum_worker.py`: standalone process entry point and diagnostic files.

These modules do not import Blender or initialize plotting. They follow the
existing standalone worker package bootstrap, since importing the viewer package
normally invokes Blender registration. External source remains authoritative.
No blend, viewer registration, preferences or installed dependencies were changed.

From the project root, a prepared request can be run in PowerShell with:

```powershell
& './blender-5.2.1-windows-x64/5.2/python/bin/python.exe' `
  'FRELLED 6/viewer/spectrum_worker.py' `
  --request 'FRELLED 6/work/spectral-extraction/examples/01_M33_point/request.json' `
  --output 'FRELLED 6/work/spectral-extraction/my-M33-run'
```

The output directory must be new. The worker preserves its request and writes
`spectrum.txt` (channel, coordinate, baseline-subtracted intensity),
`diagnostics.npz`, `metadata.json` and `status.json`. A numerical failure returns
a nonzero process exit and failed status without a spectrum. A write failure may
leave partial diagnostic files, so consumers must require complete status.
These are diagnostic products, not M4 AGES logs.

A native JSON request uses the fields in `SpectrumRequest`. Alternatively a
request can contain `source` and an `mbspect` dictionary, as the examples do.
Relative source paths resolve against the request file. The adapter accepts
historical wrapper settings. Measurement/plot metadata have no effect on M2.
Position fitting, derivatives and MIRIAD cube outputs are rejected explicitly.
Derivatives were not exposed by the reference FRELLED wrapper.

## Numerical behavior

Pixel positions use zero-based FITS pixel centres in longitude/latitude order.
They are not Blender geometry coordinates. A future adapter must account for
the existing half-pixel spatial offsets. Sky positions are native-header RA/Dec
degrees. The legacy adapter parses RA hours and declination degrees. Omitted
positions use MIRIAD's integer image centre. Native requests permit RA/Dec zero,
while the legacy adapter retains the source's zero-coordinate default sentinel.

Widths are positive odd pixel counts. Footprints use Fortran nearest-integer
rounding of the one-based centre and clip at image boundaries. Point retains
the fractional requested position in its circular beam estimator. It accumulates
`sum(beam * value) / sum(beam**2)`, not a weighted mean. Average uses the valid
pixel count. Sum divides Jy/beam data by Gaussian beam area in pixels, leaves
Jy/pixel sums in Jy, and sums other units as intensity times pixels. Recognized
Jy units are case-normalized while unknown labels retain their spelling.

Point and Sum require positive beam dimensions, matching the source task's
preflight even for Sum in other units. Point requires equal major/minor beam
dimensions, as the supplied task does. Sum supports elliptical beam area.
Beam area uses the source's radians, constants and float32 rounding. Rotated
orthogonal spatial grids are supported. Skewed grids are rejected.

Default, channel, frequency, optical and radio coordinates are implemented.
Explicit `VELO`/`relativistic` is also supported because the wrapper writes
`VELO`. Bare `VELO` in the audited source means relativistic, not radio.
Legacy `VELO-*` headers are interpreted as radio on input, following MIRIAD
`coCtype` rather than WCSLIB's unqualified optical interpretation. The task
truncates default CTYPE to `VELO` and consequently requests relativistic output.
The distinction is recorded in diagnostics. `FELO-HEL` reference coordinates
use the header's exact rest frequency and the nonlinear WCSLIB transformation.
There is no substitution of a rounded hydrogen rest frequency and no new
reference-frame correction.

Channels are one-based. Output velocities are km/s and frequencies MHz. Channel
ranges truncate fractional limits. World ranges reproduce the source's inverse
WCS, truncation and lower-channel increment rule, including reversed ranges and
clipping to the cube. They are not implemented as a generic world-value filter.

Hanning lengths 0–2 disable smoothing. Larger even lengths round **up**, as
`mbspect` does, with effective odd lengths through 15. The old GUI rounded even
entries down before invoking the task. The standalone interface follows the
task itself. Coefficients are binomial and endpoints repeat the selected first
and last channel. Smoothing acts on the accumulated numerator **before** spatial
normalization and does not smooth the denominator. This matters when flags vary
between channels. Too-short spectra are rejected before the legacy buffer's
undefined short-array behavior could occur.

Invalid spatial pixels are omitted. Any selected channel with zero spatial
weight stops extraction, including Sum. This deliberately rejects an ambiguous
zero rather than copying the legacy Sum path's possible zero for an empty
channel. FITS physical scaling and integer BLANK handling use Astropy. Invalid
floating-image BLANK keywords in the supplied Virgo header generate an Astropy
warning and are ignored. Source FITS files are opened read-only.

Baseline enabled, degree and subtract-for-display are independent. The adapter
preserves the distinction between blank order, `0` and `-0`. Degrees 0–10 are
supported. Masks exclude strictly interior samples, leaving their endpoints
eligible. Mask limits use the selected spectral convention and units. There is
no automatic profile exclusion or 50 km/s margin in M2: callers supply explicit
masks. Those GUI conveniences remain M6.

The baseline makes exactly five fits, with permanent two-sigma rejection after
each. It requires more than degree+1 samples on every pass. The fifth rejection
does not cause a sixth refit. Diagnostics distinguish fifth-fit membership from
post-fifth-clipping membership. The positive-degree solver maps coordinates to
[-1,1], uses the Forsythe recurrence, then converts back to ordinary polynomial
coefficients. Float32 operations and double-precision accumulations/evaluation
follow the source. Degree zero retains its separate arithmetic. Sign affects
only `display`. `residual` and diagnostic spectrum exports always subtract the
baseline. Baseline RMS is a fit diagnostic, not an M3 profile measurement.

## Validation actually performed

`tools/check_spectrum_science.py`: **173 standalone checks passed**, including
independently planted Gaussian flux, Point/Sum/Average and brightness units,
fractional positions and clipping, flags and varying weights, all Hanning
lengths, independent Doppler equations, ascending/descending axes, legacy VELO,
mask endpoints, polynomial order/sign/negative zero, five-pass clipping against
an independent double-precision least-squares solver, higher-degree recurrence,
degenerate/insufficient fits, scaled integer FITS, image extensions, singleton
axes, a spectral-first cube, orthogonal rotation, metadata failures, and the
worker's persisted results, failures and output overwrite refusal.

`tools/check_spectrum_references.py` verifies all eight fixture hashes against
M0 and compares four usable stored spectra:

| Reference | Channels | Maximum intensity difference | Maximum difference / peak | Fifth-fit samples |
| --- | ---: | ---: | ---: | ---: |
| M33TestOne | 80 | 3.38673e-6 Data Value | 0.000306% | 37 |
| VirgoGalaxyTestFour | 520 | 4.24628e-9 Jy/beam | 0.000361% | 336 |
| VirgoGalaxyTestTwo | 520 | 4.89466e-7 Jy | 0.000290% | 348 |
| VirgoGalaxyTestThree | 520 | 5.01910e-8 Jy | 0.000311% | 362 |

All four reported baseline sample counts match. Coordinate differences are at
most 5e-7 km/s, consistent with the printed reference rounding. The regression
budget is half a printed intensity unit in its last digit plus eight float32
epsilons of peak intensity. Coordinate budgets use half a printed last digit
plus one float32 spacing. All comparisons pass. This is not a blanket 1% rule
or proof that every individual near-zero sample has a small relative error.

Two historical Sum examples enabled position fitting. That fit does not affect
their Sum spectra, so the harness omits it explicitly. The position-fitted
Point examples are not used as M2 parity claims. Detailed arrays, per-pass
membership and differences are under [reference results](../work/spectral-extraction/references/summary.json).
[Synthetic check results](../work/spectral-extraction/synthetic/checks.json) are
also retained. Original fixture hashes remain unchanged.

Three prospective cases and matching Python outputs are ready in the
[comparison instructions](../work/spectral-extraction/examples/README.md).
Case 1 repeats M33 Point. Case 2 adds radio coordinates, Hanning 5 and degree 2
Sum extraction. Case 3 adds MHz coordinates and explicit negative-zero constant
baseline Average extraction. `tools/compare_spectra.py` reports channel agreement,
coordinate differences, absolute intensity differences and peak-scaled metrics.
All three saved requests were also executed through the actual worker command,
including relative FITS path resolution. Their saved spectra match the prepared
outputs exactly. See [delivery checks](../work/spectral-extraction/delivery-checks.json).

No MIRIAD executable was run during agent validation, no new downloads were needed, and Blender execution
was unnecessary. Rhys agreed to stop after faithful algorithm reproduction and
inspect the actual numerical comparison rather than chase an arbitrary 1% limit.

Rhys subsequently reported that Python and original MIRIAD spectra are visually
indistinguishable, numerical agreement is much better than 1%, and remaining
discrepancies are insignificant and plausibly caused by printed rounding. He
accepted M2 on 7 October 2026. This records his inspection, not a new automated
comparison of returned files. It satisfies the M2 acceptance gate together with
the standalone checks and stored-reference comparisons above.

## Limits and next action

M2 has no position fitting, parameter measurements, AGES formatting, plotting or
Blender spectral controls. General progress/cancellation and batch lifecycle
remain M6. FITS loading may materialize a full selected image in memory.
Support requires separable equatorial celestial/spectral WCS with three retained
axes. Additional singleton axes are supported, arbitrary 4D and tabular/coupled
WCS are not. Native FITS units are honored, whereas historical MIRIAD FITS
importers may ignore CUNIT. Nonstandard converted headers need separate evidence.

The source's ordinary polynomial coefficient conversion can lose accuracy at
high degree and large coordinate offsets, especially frequency coordinates.
The compatibility implementation retains that algorithm. Better-conditioned
fitting is not silently substituted. New MIRIAD runs cover only a subset of
settings, and historical binary/library versions remain unknown. These remain
documented coverage limits, not outstanding M2 acceptance gates. The next step
is M3 measurements and position fitting when separately authorised by Rhys.
