# Miriad Roadmap

Accepted specification: 7 October 2026. This document covers the main part of
phase 2, stage 10. General stage 10a–10c GUI/UX work and unrelated outstanding
features remain separate. A roadmap is not authorisation to implement every stage.

## Status and next action

| Milestone | Status | Acceptance gate |
| --- | --- | --- |
| M0 — References and specification | Complete and accepted by Rhys, 7 October 2026 | Immutable fixture mapping, dependency inventory and comparison policy |
| M1 — Native FITS exports | Complete and accepted by Rhys, 7 October 2026 | Numerical/WCS checks, Blender dialogues and Rhys's inspection |
| M2 — Extraction and baselines | Complete and accepted by Rhys, 7 October 2026 | Standalone numerical parity and synthetic checks |
| M3 — Measurements and position fitting | Complete and accepted by Rhys, 7 October 2026 | Valid reference agreement and explicit failure rejection |
| M4 — AGES text products | Complete and accepted by Rhys, 8 October 2026 | Successful catalogue-script validation |
| M5 — Matplotlib plotting | Complete and accepted by Rhys, 8 October 2026 | 165 automated checks, real Windows Qt batch, PNG/PS outputs and successful user review of all publication refinements |
| M6 — FRELLED spectral controls | Complete, 9 October 2026, following Rhys's authorised final refinements | Earlier 362 targeted checks, final 54 Blender checks and desktop review. Aligned controls, tooltips, signed-order dropdown, separation, clean overwrite and GUI rename |
| M7 — Spectral experience refinements | Complete, 9 October 2026, following Rhys's authorised final entry-field refinement | Terminal measurements, plot properties, ALFALFA S/N, three-pixel masks and unrestricted Pre-Hanning entry. Position-fitting improvements deferred |

**M0 and M1 are complete.** Rhys confirmed that masking and FITS cubelets work
exactly as intended and accepted the roadmap on 7 October 2026. See the
[M1 implementation and validation report](../FRELLED%206/docs/FITS_OPERATIONS.md)
and [reference audit](../FRELLED%206/docs/MIRIAD_REFERENCE_AUDIT.md).
M2 standalone extraction and baseline fitting is implemented. 173 standalone
synthetic checks and four stored-spectrum comparisons pass. The largest
intensity discrepancy is 0.000361% of the reference spectrum's peak amplitude.
Rhys accepted M2 on 7 October 2026 after reporting indistinguishable Python/MIRIAD
plots and numerical agreement much better than 1%. He considers the remaining
differences insignificant and plausibly due to output rounding. See the
[M2 implementation report](../FRELLED%206/docs/SPECTRAL_EXTRACTION.md)
and [comparison instructions](../FRELLED%206/work/spectral-extraction/examples/README.md).
M3 is implemented with 141 new standalone checks, five valid historical
comparisons and rejection of the pathological M33 fit. The 173 M2 checks still
pass. Fitted Virgo Point spectral disagreement is 0.000104% of reference peak.
See the [M3 report](../FRELLED%206/docs/SPECTRAL_MEASUREMENTS.md) and
[runnable examples](../FRELLED%206/work/spectral-measurements/examples/README.md).
Rhys confirmed matching spectral and position/beam measurements and accepted M3
conditional on warning-path terminal output. This is now implemented: diagnostic
measurements at original coordinates for the legacy large-error warning, with
hard failures warning-only and all rejected analyses retaining failed status.
32 additional reporting checks pass.
M4 now provides Quick inputs and Full AGES logspec products, with 120 formatter/
lifecycle checks and all numerical regressions passing. See the
[M4 contract and validation](../FRELLED%206/docs/SPECTRAL_AGES.md) and
[ready-made Quick/Full examples](../FRELLED%206/work/ages-products/examples/README.md).
Rhys accepted M4 on 8 October after successful catalogue-script validation.
M5 now provides a separate Matplotlib/PySide6 window, automatic PNG/Postscript,
None without plotting imports, independent annotations and Save As. See the
[M5 report](../FRELLED%206/docs/SPECTRAL_PLOTTING.md) and
[runnable examples](../FRELLED%206/work/spectral-plotting/examples/README.md).
Rhys accepted M5 on 8 October, confirming all refinements work correctly. M6 now
provides saved Blender controls, asynchronous jobs, cancellation, automatic masks,
robust Y Auto and explicit fit actions. Rhys positively reviewed the core and
requested compact controls, split Results/Diagnostics folders, combined plot modes,
coordinate descriptions and W50-based cursor/move actions. These are implemented.
The second refinement adds aligned columns, angular separation, clean overwritten
science filenames and output renaming through FRELLED.
See the
[M6 implementation and validation](../FRELLED%206/docs/SPECTRAL_CONTROLS.md).
Rhys positively reviewed the refined GUI, separation and output names on
9 October and authorised completion after the final alignment/tooltips pass.
That pass is implemented and checked, including a signed-order Baseline dropdown.
M6 and the reduced M7 scope are complete. Rhys authorised M7 completion after
the final Pre-Hanning entry-field refinement. See the [M7 report](../FRELLED%206/docs/SPECTRAL_M7.md).

## Architecture and interfaces

Operate directly on the Analysis FITS file. No Miriad installation, Miriad-format
conversion, UV processing or interferometric reduction is included. Arbitrary
multidimensional FITS support and the wider Miriad task catalogue are deferred.

Keep numerical modules independent of Blender and plotting, using the existing
standalone-worker pattern and shared FITS/coordinate conventions. Blender supplies
requests and status. Matplotlib consumes results. AGES formatting is separate.

- **Export request:** source FITS, selected region geometry and destinations.
- **Spectrum request:** source FITS, position, extraction widths, spectral
  convention, ranges, masks, smoothing, baseline and fit settings.
- **Spectrum result:** channel coordinates, extracted and baseline-subtracted
  spectra, baseline, masks, measurements, fit diagnostics, units and provenance.

## Milestone contracts

### M0 — Reference foundation

Record the two M33 and four Virgo text examples as immutable fixtures, paired
with the original 300×270×80 M33 cube and supplied 620×139×520 Virgo cube. Do not use
the smaller M33 cube to reproduce these examples. Preserve hashes and source
versions. Audit the supplied Fortran and retrieve `lsqfit`, `wpfit`, `hcoeffs`,
`hannsm`, `GetBeam`, their numerical helpers and relevant FITS/coordinate behaviour.
The supplied program remains the behavioural reference when newer upstream code
differs. Request additional material only if necessary behaviour cannot be recovered.

### M1 — Mask FITS and Make FITS

Add two buttons in a compact Analysis panel, without a Miriad file selector.

**Mask FITS** opens a save dialogue at the Analysis directory, suggesting
`<source>_masked.fits`. Set voxel centres inside the union of selected actual
region interiors to NaN. Honour rotation and scaling. Use analytic primitive
interiors and validated closed interiors for other meshes, with explicit errors
for unsupported geometry. Never silently substitute bounding boxes. Preserve
outside values, existing invalid pixels, applicable headers and other HDUs.
Promote integer data exactly where possible and document source/regions in HISTORY.

**Make FITS** opens a directory chooser defaulting to the Analysis directory.
Write `<source>_<region-name-and-number>.fits` for each region, using rectangular
axis-aligned enclosing bounds and established voxel-centre inclusion. Clip to the
cube and report empty intersections. Adjust WCS reference pixels for the crop,
preserving axis order and supported singleton dimensions. Record source, region
and original bounds in HISTORY.

Reject input overwrite, require confirmation for existing outputs, validate names
and collisions before writing, stage files beside their destinations and report
completed/failed outputs. Preserve Display/Analysis choices and region selection.

### M2 — Standalone extraction and baseline fitting

Use bundled Python with no Blender execution or plotting. Implement default,
channel, frequency, optical and radio velocity coordinates, Point/Sum/Average
weighting, unit-dependent beam normalization, spatial widths and spectral selection.
Missing required beam information is an error. Preserve Miriad's Point estimator,
not a generic weighted mean. Handle invalid pixels/channels explicitly.

Reproduce Hanning coefficients, endpoints and operation order, then robust
polynomial fitting with the source's clipping thresholds, iterations and endpoint
rules. Internally separate baseline enabled, degree and subtract-for-display so
no fit, zero order and negative zero are distinguishable. Sign changes plotting
only. Measurements and exported spectra always use the baseline-subtracted values.

### M3 — Measurements and legacy position fitting

Implement extrema, RMS/SNR, ordinary/robust moments and width-maximised/minimised
20%/50% crossings, widths and velocities. Represent unavailable measurements
explicitly. Then reproduce the profile-derived moment map, Gaussian plus constant,
initialization, fitted parameters and uncertainties. Use accepted fitted positions
for Point extraction as Miriad does.

Default displacement tolerance is **3 pixels radially in the original spatial
pixel plane**. Reject non-convergence, non-finite results, invalid uncertainties,
positions outside the permitted image/extraction area and excessive displacement.
Report initial/attempted positions, displacement and reason. Stop that region's
analysis and continue other batch regions. The pathological M33 example must be
rejected in production. Rhys's 7 October follow-up authorises terminal-only
diagnostic fallback to input coordinates for the legacy large-position-error
warning. Preserve failed status and do not save success-shaped AGES/spectrum
products. Hard solver/covariance failures remain warning-only.

### M4 — AGES-compatible products

Quick runs analysis and preview but saves only the historical input parameter
file. Full additionally saves the combined `_logspec.txt` inputs, measurements and
spectrum. Use the established `Mbspect` directory. Preserve section order, keys,
comment prefixes, measurement identifiers, precision, column order and unavailable
result conventions. Retain legacy syntax while truthfully identifying the FITS
input. Put native-only settings and detailed diagnostics in a separate provenance
record. Failed analyses must not create success-shaped AGES products.

Compare numerical results separately from formatting. Require fixture-format
checks and Rhys's actual AGES parser/upload check before acceptance.

### M5 — Plotting outside Blender

Begin only after numerical parity is accepted. Provide Graphical, PNG, Postscript
and None. Bundle PySide6 for a separate Matplotlib Qt window, with no user-managed
dependency installation. Reproduce dashed masked intervals, dotted profile bounds
and peak/width symbols. Independently toggle masks, profile bounds, baseline, peak
and width annotations. Provide Save As with destination and format choices.

Blank/default comments show the region name. Automatic PNG/Postscript outputs go
in the FRELLED directory and use region names. Use one graphical window with region
selection for batches. Display toggles/Y limits never alter measurements. Verify
None without initializing a GUI backend.

### M6 — FRELLED controls and lifecycle

Preserve the screenshot's general grouping. Rename Y-axis to **Beam weighting**,
defaulting to Point. X-axis Default follows the Analysis spectral convention.

- X Auto: centre velocity ±2000 km/s, converted to the selected convention and
  clipped for analysis. Offer centre/half-width entry for symmetric ranges.
- Y Auto: median minus two robust noise sigmas and about 10% maximum headroom,
  handling negative and constant spectra.
- Profile Auto: region spectral bounds.
- Mask Auto: other analysis regions whose sky footprints overlap the target
  extraction footprint. Independently enable target-profile exclusion with an
  editable default margin of 50 km/s on each side.
- Manual masks: additive pairs such as `[500, 700], [1500, 1723]`, parsed without
  executing code and validated before running.
- Hanning: zero disables smoothing, with audited compatible lengths supported.
- Width: zero derives positive odd spatial widths rounded down from the region.
  An explicit positive odd width applies to both spatial dimensions. Rhys confirmed
  retaining this convention on 9 October.
- Baseline: signed integer orders -10 to 10 in a dropdown, with distinct "-0",
  "0" and Off. Migrate earlier signed text settings.
- Position fitting: expose its toggle and pixel tolerance.

Masks exclude baseline samples, not original FITS values or automatically profile
measurements. Run spectral jobs outside Blender's UI process with progress,
cancellation and per-region errors. Persist settings and label results with their
region/settings. Never relabel an old spectrum merely because selection changes.
Provide explicit cursor/marker actions at accepted fitted positions.

### M7 — Refinements

Rhys reduced the scope on 9 October after a 34-source exercise found no clear,
unexplained position-fitting failures. Improved fitting is deferred until a
reproducible unexplained failure is available. Retain the current fitter and guards.

- Show readable measurements in Blender's terminal for Quick as well as Full.
- Add plot parameters: robust moment 0 as "Total flux", peak S/N, ALFALFA integrated
  S/N, maximised W50 centre, W50 and W20. Align with the axes' right edge, falling
  below existing descriptions when space is insufficient.
- Ignore auto-mask intersections spanning less than three pixels in either spatial
  direction. Exactly three counts. Continue using clipped projected geometry.
- Add saved "Pre-Hanning" as a regular integer entry on the left, aligned with
  Width, with Plot on the right. Use a soft upper limit of 15 without imposing a
  hard maximum. Declare prior binomial smoothing without resampling, default 0.
  For integrated S/N use the
  combined pre/m­bspect kernels' FWHM and local WCS velocity spacing. Rhys explicitly
  confirmed this instead of `(N+1)/2` for arbitrary/successive passes.

Implementation and checks: [M7 report](../FRELLED%206/docs/SPECTRAL_M7.md).
Complete following Rhys's review and authorised final refinement on 9 October.

## Validation and continuity

Compare intermediate channel selection, coordinates, weights, smoothing, baseline,
clipping membership, residuals and fit parameters as well as final measurements.
Set tolerances from reference precision and documented numerical rounding before
accepting results. Explain larger deviations individually, never by blanket
tolerance relaxation.

Synthetic tests must cover known flux/position, all weighting modes and beam units,
ascending/descending axes and conventions, NaNs/missing metadata, clipping/edges,
insufficient baseline channels, polynomial degree/sign, masks, smoothing,
unavailable widths, exact region shapes, overlaps, integer FITS, WCS round trips
and weak/displaced/degenerate/non-convergent fits.

Keep detailed evidence in feature reports. Distinguish implementation, automated
checks and user acceptance. Preserve dated handoffs when replacing current status.
The six examples all use default spectral coordinates and first-order baselines,
so their agreement alone cannot validate the other settings. The historical
Miriad binary/library versions remain unknown. See the audit for retrieved source
provenance and the numerical differences that must be checked during M2/M3.
