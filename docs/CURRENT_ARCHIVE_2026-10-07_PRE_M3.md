# Current handoff — 2026-10-07

## Current scope and next action

Stage 10 **M2 standalone spectral extraction and baseline fitting is complete
and accepted by Rhys on 7 October 2026**. He reports that plots of the Python
and original MIRIAD spectra are indistinguishable, numerical agreement is much
better than 1%, and remaining differences are insignificant and plausibly output
rounding. This is user-reported validation, not an additional agent-run comparison.
M0/M1 and Stage 9 remain complete and accepted. The next milestone is M3,
measurements and position fitting, when Rhys authorises it. Do not start it automatically.

Rhys agreed that exact equality is unnecessary and suggested 1% as likely more
than adequate. His instruction is to reproduce the algorithms faithfully, stop
there and inspect actual discrepancies rather than keep refining to a guessed
tolerance. No blanket 1% pass rule has been adopted.

The [Miriad Roadmap](MIRIAD_ROADMAP.md) contains the accepted M0–M7 contracts and
gates. General Stage 10a–10c UI/UX work remains separate. The pre-M2 handoff is
preserved in [the archive](CURRENT_ARCHIVE_2026-10-07_PRE_M2.md).

## M2 implementation and evidence

Authoritative modules are `FRELLED 6/viewer/spectrum_science.py`,
`spectrum_baseline.py` and `spectrum_worker.py`. They run with bundled standalone
Python, without Blender or plotting. The [implementation report](../FRELLED%206/docs/SPECTRAL_EXTRACTION.md)
documents interfaces, arithmetic, checks and limitations. The worker accepts a
native JSON request or a legacy `mbspect` parameter dictionary and writes a
three-column residual spectrum plus NPZ/JSON diagnostics into a new directory.
These are diagnostic products, not AGES logs. No master blend update is needed.

Implemented: Point/Sum/Average extraction, beam normalization, spatial widths,
fractional sky/pixel positions, spectral selection, default/channel/frequency/
optical/radio coordinates, Hanning smoothing and robust polynomial baselines.
The circular-beam Point estimator divides by squared beam weights. Smoothing
precedes normalization. Baseline masks exclude strictly interior samples.
Five clipping passes preserve mixed float32/double arithmetic and the Forsythe
recurrence. Baseline enabled, degree and display subtraction are independent,
including negative zero. Exports always use baseline-subtracted values.

Native pixel positions are zero-based FITS centres, with no Blender half-pixel
offset. Output channels are one-based, frequency is MHz and velocity km/s.
Bare `VELO` in the source task means relativistic velocity. Legacy `VELO-*`
input is interpreted as radio, then default task output requests relativistic
velocity. These distinctions are explicit and tested. The GUI's eventual
Analysis-convention mapping remains M6.

Validation: **173 standalone checks passed**, covering independently planted
flux, all weighting modes and beam units, Doppler equations, reversed axes,
flags/changing weights, smoothing endpoints, baseline masks/orders/signs,
five-pass membership against independent least squares, FITS scaling/axis
layouts, metadata failures and the worker process/output lifecycle.
Four stored spectra also pass precision-based regression budgets. Their maximum
intensity differences are 0.000290–0.000361% of peak amplitude. Coordinates agree
within 5e-7 km/s and all four reported baseline sample counts match.

The two stored Sum examples may omit position fitting because it does not enter
Sum extraction. Position-fitted Point examples are not M2 parity claims. All
eight original fixture hashes match M0. No MIRIAD executable ran during agent validation, no downloads
were required and no Blender execution was needed. The prepared new cases add
radio/degree-two/Hanning-five Sum and frequency/constant-baseline Average to
the existing M33 Point case. Rhys subsequently accepted the spectral comparison
as described above. The [prepared cases](../FRELLED%206/work/spectral-extraction/examples/README.md)
remain available for reproduction.

M2 rejects channels with zero spatial weight, missing required beam metadata,
noncircular Point beams, insufficient baseline samples, skewed spatial pixels
and tabular/coupled WCS. It supports equatorial cubes and additional singleton
axes, not arbitrary 4D. FITS loading may materialize the selected image in
memory. High-degree ordinary polynomial coefficients retain the source's
cancellation risk. Position fitting, measurements, AGES formatting, plotting,
automatic masks/margins and GUI jobs/cancellation remain later milestones.

## Native FITS operations

`fits_operations.py` and `fits_export.py` remain accepted. “Mask FITS” masks the
union of actual selected-region interiors at voxel centres. It preserves outside
values and rejects unsupported geometry. “Make FITS” creates clipped rectangular
cubelets with corrected primary/alternate WCS and retained extra HDUs. Both use
Analysis FITS input, block source overwrite, review existing outputs and stage
writes. Earlier checks passed: 54 standalone, 19 background Blender and five
real-data checks, plus dialogue/screenshots and source hash verification. See
the [FITS operations report](../FRELLED%206/docs/FITS_OPERATIONS.md).

## Accepted future decisions and established limitations

M0's [reference audit](../FRELLED%206/docs/MIRIAD_REFERENCE_AUDIT.md) maps the
original 80-channel M33 and 520-channel Virgo cubes to six historical logs and
pins numerical helper sources. Historical executable/library versions remain
unknown. Supplied source governs behavior, with recorded upstream differences.
Examples govern later AGES formatting. Do not use the smaller M33 fixture.

Future defaults remain Point weighting, profile exclusion with an independently
editable 50 km/s margin, and three-pixel radial position-fit tolerance. Failed
position fits stop that region. Quick saves inputs only. Full adds AGES products
and requires Rhys's real parser/upload check. Separate Matplotlib/PySide6 plotting
starts after numerical acceptance. Improved fitting remains a later selectable
mode. No plotting backend was installed for M2.

Earlier display, regions, maps and catalogue work remain accepted. Sum flux is
still a placeholder. External Python is authoritative. Data `(x,y,channel)` maps
to Blender `(x,channel*stretch,y)`. Preserve selectable regions, outlines and
saved user preferences. Follow [Blender execution rules](BLENDER_WORKFLOW.md)
when needed. Native close-save can overwrite the master. Portable packaging,
cache pruning, full-range scalar storage, opacity compensation, wider headers
and the default 2.7 keymap remain deferred. Use the [evidence index](EVIDENCE_INDEX.md)
on demand. Preserve supplied data, legacy sources and `User Stuff/`.
