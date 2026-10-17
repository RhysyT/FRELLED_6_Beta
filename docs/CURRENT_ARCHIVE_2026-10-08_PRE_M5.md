# Current handoff — 2026-10-07

## Current scope and next action

Stage 10 **M4 AGES text products are implemented and automatically checked**.
Acceptance remains pending Rhys's comparison with actual mbspect output and his
real AGES parser/upload workflow. Ready-made Quick and Full files are linked in
the [M4 examples](../FRELLED%206/work/ages-products/examples/README.md). The next
action is that user validation. Do not begin M5 or later milestones automatically.

M0–M3 and Stage 9 remain accepted. Rhys accepted M3 on 7 October, including his
conditional request for failure-mode terminal reporting, subsequently implemented
and checked. He confirmed matching spectral and position/beam measurements and
deferred manual sexagesimal validation to M4. He wants faithful algorithms and
investigation of actual discrepancies, with no guessed blanket 1% acceptance rule.
The [Miriad Roadmap](MIRIAD_ROADMAP.md) holds the accepted M0–M7 contracts.
The [pre-M4 handoff](CURRENT_ARCHIVE_2026-10-07_PRE_M4.md) preserves prior detail.

## M4 implementation and evidence

`FRELLED 6/viewer/spectrum_ages.py` is authoritative for AGES serialization,
separate from the readable terminal formatter. The standalone `spectrum_worker.py`
accepts `--save-mode quick|full|diagnostic`, retaining diagnostic as the default.
Use a new job output directory. Accepted AGES products go into its `Mbspect`
directory, shared across a batch. Individual job status records remain separate.

Quick performs the analysis and saves `<name>_mbspect.txt` inputs plus a separate
input-provenance JSON, with no saved measurements or spectrum. Full adds
`<name>_logspec.txt` with commented inputs, measurements and residual spectrum.
Its provenance holds native settings and detailed results outside the AGES text.
The graphical preview and GUI remain M5/M6 work. Historical `/XSERVE` settings
remain recorded in examples but no plotting occurs, explicitly noted in provenance.

The [M4 report](../FRELLED%206/docs/SPECTRAL_AGES.md) specifies key/section order,
blank values, comments, measurement identifiers, Fortran-style numeric fields,
units and unavailable results. Spectrum rows are exactly 48 characters, with
exponential precision 5/9/5 for channel/coordinate/intensity. Files use UTF-8
without BOM and CRLF. Input and fitted sexagesimal coordinates retain hundredth
seconds, signed sub-degree declination and proper carry/wrap. Quick and Full use
the actual FITS path in `in=` and `#File:`. Existing outputs are never overwritten.
Unsafe names and batch collisions are rejected. Write failures remove newly
created partial products. Require each region's complete status before consuming.

Two fixture anomalies are documented rather than copied silently. Three Virgo
files have `#BPA=0.0` instead of the width-minimiser heading. Rhys says the files
were not edited, does not know why BPA appears and prefers omitting it pending
careful checking. The writer uses `#      Width minimiser:`. TestTwo's historical
spectrum comment incorrectly names TestOne, so new output follows its own input
comment. Verify these differences with AGES. Unavailable widths retain legacy
warning/omission rules. Undefined moments and a missing column in a partially
available maximised-width table use aligned `NaN`, rather than undefined Fortran
memory. These cases lack accepted fixtures and still need downstream validation.

**Validation: 120 M4, 173 M2, 141 M3 and 32 failure-reporting checks passed.**
Five accepted fixture layouts match exactly when supplied their printed reference
numbers, apart from the explicitly recorded path/BPA/comment exceptions. Numerical
comparisons pass separately with existing precision budgets. All eight original
fixture hashes match M0. Both delivered example batches were run through the real
native worker: five successful regions, with pathological M33TestTwo rejected and
no AGES products saved for it. No MIRIAD executable or Blender ran for M4.

## Accepted numerical behavior and remaining limits

Authoritative numerical modules are `spectrum_science.py`, `spectrum_baseline.py`,
`spectrum_measurements.py` and `spectrum_position.py`. See
[M2 extraction](../FRELLED%206/docs/SPECTRAL_EXTRACTION.md),
[M3 measurements](../FRELLED%206/docs/SPECTRAL_MEASUREMENTS.md) and the
[reference audit](../FRELLED%206/docs/MIRIAD_REFERENCE_AUDIT.md).
Measurements and exported spectra always use baseline-subtracted values. Profile
endpoints are strict. Intensity clipping affects moments/mean S/N, not extrema or
widths. Unavailable numerical results retain explicit reasons.

Position fitting uses a raw profile-sum map and Gaussian plus constant. Accepted
positions change Point weights inside the original footprint. Sum/Average keep
their original extraction. Default radial tolerance is three original spatial
pixels. Solver, covariance, uncertainty, image/footprint and displacement failures
reject the region and batch processing continues. The legacy large-position-error
warning prints diagnostic measurements at original coordinates while preserving
failed status and no saved spectrum/AGES product. Hard solver failures remain
warning-only. See the M3 report for the terminal diagnostics contract.

SciPy MINPACK LMDIF retains source settings and REAL callbacks, with double solver
arithmetic and NumPy covariance inversion. This is not claimed bit-identical to
the historical binary. Prior deliberate guards/corrections remain documented.
Five accepted reference spectra differ by only 0.000104–0.000361% of peak.
Pathological M33's attempted 125.60-pixel displacement remains rejected.

Position fitting requires unrotated spatial axes, while extraction alone supports
orthogonal rotation. Supported WCS remains separable equatorial three-axis plus
optional singleton axes, with required beam metadata and circular Point beams.
Fits can materialize data in memory. High-degree polynomial cancellation and
unknown historical library versions remain limitations. Improved fitting is M7.
The Virgo FITS now resides in `MiriadReference/Comparisons` with its original hash.
Old M2 example requests need source-path updates if rerun.

## Other work and deferred decisions

Native Mask FITS and Make FITS remain accepted. See
[FITS operations](../FRELLED%206/docs/FITS_OPERATIONS.md). Earlier display, regions,
maps and catalogues remain accepted. Sum flux is still a placeholder.

Future defaults remain Point weighting, automatic profile exclusion with an
independently editable 50 km/s margin and three-pixel fit tolerance. Separate
Matplotlib/PySide6 plotting, GUI controls, jobs/cancellation and automatic masks
remain later milestones. External Python stays authoritative. No master blend
update is needed for M4. Preserve selectable regions, outlines and preferences.
Native positions use zero-based FITS centres without Blender's half-pixel offset.
Follow [Blender workflow](BLENDER_WORKFLOW.md) before Blender execution. Portable
packaging, cache pruning, full-range scalar storage, opacity compensation, wider
headers and the default 2.7 keymap remain deferred. Preserve supplied data, legacy
sources and `User Stuff/`.
