# Current handoff — 2026-10-07

## Current scope and next action

Stage 10 **M3 measurements and legacy position fitting is complete and accepted
by Rhys on 7 October 2026**, including his conditional request for failure-mode
terminal reporting, now implemented and checked. He confirms that spectral
measurements and position/beam parameters match original mbspect. He deferred
manual sexagesimal position validation to M4. M0, M1, M2 and Stage 9 remain
accepted. The next action is separately authorised M4 AGES formatting.
Do not begin later milestones automatically.

The [Miriad Roadmap](MIRIAD_ROADMAP.md) contains the accepted M0–M7 contracts.
General Stage 10a–10c UI/UX remains separate. The
[pre-M3 handoff](CURRENT_ARCHIVE_2026-10-07_PRE_M3.md) preserves M2's full status.
Rhys accepted M2 after reporting indistinguishable Python/MIRIAD spectra and
agreement much better than 1%. He wants faithful algorithms followed by checking
actual discrepancies, without refining towards a guessed tolerance. No blanket
1% acceptance rule has been adopted.

## M3 implementation and evidence

Authoritative modules are `FRELLED 6/viewer/spectrum_measurements.py` and
`spectrum_position.py`, connected through `spectrum_science.py` and
`spectrum_worker.py`. They run with bundled standalone Python, without Blender
or plotting. The [M3 report](../FRELLED%206/docs/SPECTRAL_MEASUREMENTS.md) documents
interfaces, numerical choices, checks and limitations. No master blend update
is needed. [Runnable examples](../FRELLED%206/work/spectral-measurements/examples/README.md)
include accepted Virgo Point/Sum analyses and intentionally rejected M33.

Implemented: extrema, clipped baseline RMS, peak/mean S/N, ordinary and robust
moments, and independent width-maximised/minimised 20%/50% crossings, widths and
centres. Measurements always use baseline-subtracted values. Profile endpoints
are strict. Intensity clipping affects moments/mean S/N, not extrema/widths.
Unavailable results carry explicit reasons rather than fabricated zero widths.

Position fitting sums raw profile channels into a map, then fits seven Gaussian
plus constant parameters with the original initialization. Accepted positions
change Point weights within the original extraction footprint. Sum/Average
spectra retain their original extraction. Results include fitted parameters,
uncertainties, physical/sky conversions, initial/attempted positions and radial
displacement in original spatial pixels. The default tolerance is three pixels.

Non-convergence, non-finite results, nonpositive widths, invalid covariance/errors,
positions outside the image/extraction area, excessive displacement and either
position error above one pixel reject that region. No fallback is accepted as a
successful analysis. At Rhys's request, converged fits with valid uncertainties
but position errors above one pixel now print diagnostic spectral measurements
using the original input coordinates, like the legacy warning path. Hard solver/
covariance failures print warnings without a retry. `failure-diagnostics.txt`
preserves the terminal text, with diagnostic-only values also in failed status.
Batch requests continue other regions. Rejected fits produce no saved spectrum
or success-shaped measurement product. Terminal coordinates now use sexagesimal
format. The worker adds `measurements.json` and a position map in
NPZ, with measurements also in metadata. These are diagnostic products, not
AGES logs. Output directories must be new and consumers must require complete
status before reading potentially partial outputs.

**Validation: 173 M2, 141 M3 and 32 failure-reporting checks passed.** These cover
planted flux/positions/widths, absorption, reversed axes, missing samples,
unavailable results, covariance guards, conventions, axis permutations, clipping,
noise-only/degenerate/non-convergent fits and batch failure isolation. All eight
original fixture hashes match M0. Five usable historical examples pass printed
precision plus documented REAL rounding budgets for spectra, measurements and
fitted parameters/errors. Maximum spectral discrepancies are 0.000104–0.000361%
of peak. The newly fitted Virgo Point case is 0.000104%. Pathological M33TestTwo
is rejected: its attempted displacement is 125.60 pixels, outside the footprint,
with an invalid negative width. No MIRIAD executable ran during these checks.
The fallback spectrum's printed numerical measurements match Rhys's supplied
`MbspectFailExample.txt` (also present in the immutable M33 fixture). Rejected
runaway-fit parameters differ between solvers and remain explicitly unaccepted.

The Virgo FITS fixture now resides in `MiriadReference/Comparisons/`; its original
hash is unchanged. M3's harness and requests resolve that location. Old M2 example
requests retain their original paths, so they need a source-path update if rerun.

## Numerical choices and remaining limitations

M3 uses SciPy MINPACK LMDIF with the source's explicit settings and REAL callback.
Solver arithmetic is double precision. Covariance follows the source's finite
differences and normal-matrix construction but uses NumPy inversion rather than
KROUT. These differences are documented and tested against supplied parameters
and uncertainties, not claimed bit-identical. The port avoids an unassigned
Gaussian-tail buffer and corrects the spectral-first branch's extra square root
in positional errors. Undefined robust/width indexing becomes unavailable output.

Position fitting requires unrotated spatial axes. M2 extraction without fitting
still supports orthogonal rotated grids. Other existing limits include separable
equatorial three-axis WCS with optional singleton axes, no arbitrary 4D/tabular/
coupled WCS, required beam metadata and circular beams for Point. Fits can
materialize FITS data in memory. High-degree polynomial cancellation risk remains
as in the source. Improved fitting is deferred to M7. Historical binary/library
versions remain unknown. See [M2 details](../FRELLED%206/docs/SPECTRAL_EXTRACTION.md)
and the [reference audit](../FRELLED%206/docs/MIRIAD_REFERENCE_AUDIT.md).

## Other accepted work and future decisions

Native “Mask FITS” and “Make FITS” remain accepted. They use Analysis input,
preserve supplied data, prevent source overwrite, review existing outputs and
stage writes. “Mask FITS” uses actual selected-region interiors. “Make FITS”
exports clipped rectangular cubelets with corrected WCS and retained extra HDUs.
See [FITS operations](../FRELLED%206/docs/FITS_OPERATIONS.md).

Future defaults remain Point weighting, automatic profile exclusion with an
independently editable 50 km/s margin, and three-pixel radial fit tolerance.
Quick saves inputs only. Full adds AGES products and requires Rhys's actual
parser/upload check. Separate Matplotlib/PySide6 plotting follows numerical
acceptance. GUI controls, jobs/cancellation and automatic masks remain later work.

Earlier display, regions, maps and catalogue work remain accepted. Sum flux is
still a placeholder. External Python is authoritative. Native positions use
zero-based FITS centres without Blender's half-pixel offset. Data `(x,y,channel)`
maps to Blender `(x,channel*stretch,y)`. Preserve selectable regions, outlines and
saved preferences. Follow [Blender workflow](BLENDER_WORKFLOW.md) before running
Blender. Native close-save can overwrite the master. Portable packaging, cache
pruning, full-range scalar storage, opacity compensation, wider headers and the
default 2.7 keymap remain deferred. Use the [evidence index](EVIDENCE_INDEX.md)
on demand. Preserve supplied data, legacy sources and `User Stuff/`.
