# Current handoff — 2026-10-08

## Current scope and next action

Stage 10 **M5 is complete and accepted by Rhys on 8 October 2026**, including all
publication refinements and the final tick/legend/description changes. Rhys reports
that everything works perfectly. M4 was accepted after catalogue-script validation.
**Next: resume M6 in a new user-initiated conversation.** Its scope is the FRELLED
spectral controls and job lifecycle in the roadmap. No M6 implementation was begun
in this conversation. Working M5 entry points are
[Open_spectra.cmd](../FRELLED%206/work/spectral-plotting/examples/Open_spectra.cmd)
and the [plotting examples](../FRELLED%206/work/spectral-plotting/examples/README.md).
Do not begin M6 or M7 automatically. The
[Miriad Roadmap](MIRIAD_ROADMAP.md) holds the accepted contracts.
The [pre-M5 handoff](CURRENT_ARCHIVE_2026-10-08_PRE_M5.md) preserves M4 detail.

M0–M3 and Stage 9 remain accepted. Rhys wants faithful algorithms and investigation
of actual discrepancies, without a guessed blanket 1% acceptance rule. The M4
catalogue-script acceptance supersedes the previous handoff's pending parser check.

## M5 implementation and checks

Authoritative presentation modules are `FRELLED 6/viewer/spectrum_plot.py` and
`spectrum_plot_window.py`, integrated by `spectrum_worker.py`. Numerical modules
are unchanged. The [M5 report](../FRELLED%206/docs/SPECTRAL_PLOTTING.md) documents
interfaces, dependencies, output handling and validation evidence.

The standalone worker accepts `--plot-mode graphical|png|postscript|none`, independently
of diagnostic/quick/full saving. None remains the backward compatible CLI default
and imports neither Matplotlib nor Qt. Automatic file modes use Agg without Qt.
Graphical opens one separate Qt window after the batch finishes, selecting only
successful regions. Changing regions updates both name and data, and retains each
region's annotation choices and Y limits during the session. The launcher reruns
reference analysis into a new Quick folder on every use. This is outside Blender.

Masks have dashed bounds, profile limits dotted bounds, peak a filled circle,
maximised width crossings circles and minimised crossings crosses. Each annotation
category has an independent toggle. Baseline and marker offsets follow the raw or
baseline-subtracted display choice. Plot changes never modify measurements or
result arrays. Blank/default comments show the region name. Custom comments retain
region identification in a footer. Title, legend and description can be hidden.
All plot text uses Times New Roman (serif fallback). Doubled major ticks and
unlabelled minor ticks appear on all four sides. "Internal ticks" toggles direction
(external by default). The legend clears the ticks by one minor tick length.
The description is anchored below the left X-axis endpoint. Known Jy/K intensities use adaptive
SI prefixes, with unchanged scientific units. Y fields display current limits in
the plotted unit on load and after automatic limits/zoom. An axes width/height
control gives physical aspect ratios, including square axes at 1. Default sizing
still fills the canvas. Save As offers destination and PNG/PS/PDF/SVG
choices, confirming replacements. Automatic PNG/PS files use region names in the
inner FRELLED directory unless an explicit plot directory is supplied. Existing
files are not overwritten automatically.

Project-local Python now contains PySide6/Shiboken6 6.11.2 and Matplotlib 3.11.1.
No user installation or changes to system Python, PATH or preferences are needed.
Qt controls use Matplotlib's bundled font for reliable offscreen rendering too.

**165 M5 checks passed**, covering tick direction/legend spacing/description anchors,
publication fonts/ticks, adaptive units, physical
aspect ratios, populated Y fields, presentation isolation, controls, formats,
collisions, rollback, batch failures and no plotting imports in None mode. A real
Windows Qt run checked the event loop, exposed window, all five successful region
selections, Quick products and closure. Its screenshot and representative Virgo
PNG were visually inspected. A shutdown garbage-collection ResourceWarning was
recorded in that test, without a failed preview or surviving window. Printing PS
remains untested. Rhys completed interactive review and accepted M5. **120 M4 and 32 existing
failure-reporting checks passed.** Ten reference Full input/logspec files remained
byte-identical to M4 with PNG plotting enabled. Prepared PNG/Full and PS/Quick
batches each plotted five accepted regions and rejected pathological M33TestTwo.
Updated files are in [publication examples](../FRELLED%206/work/spectral-plotting/publication-examples/README.md).
No Blender run or master-blend update was needed.

The older tests reproduced sandbox failures inside their newly created temporary
directories, then passed with approved execution outside the sandbox. No old ACLs
were changed. New M5 checks use ordinary uniquely named workspace directories.
Current source and handoff writes worked normally.

## Accepted products and numerical behavior

`spectrum_ages.py` remains authoritative for AGES formatting, separate from readable
terminal reports. Quick saves input/provenance files. Full adds the combined
logspec measurements and residual spectrum. Quick plotting uses in-memory results,
without writing a spectrum. Explicit PNG/PS modes add their requested plot files.
AGES text formatting is unchanged. Graphical provenance records preview completion
as unknown when written before the window opens. A separate preview-status JSON
records opening, closure or failure. Scientific completion is distinct from preview
failure. Automatic plot failures fail that region and allow the batch to continue.
See [M4 details](../FRELLED%206/docs/SPECTRAL_AGES.md).

Authoritative science remains `spectrum_science.py`, `spectrum_baseline.py`,
`spectrum_measurements.py` and `spectrum_position.py`. Measurements and exports use
baseline-subtracted values. Profile endpoints are strict. Intensity clipping affects
moments/mean S/N, not extrema or widths. Unavailable results retain explicit reasons.
See [M2](../FRELLED%206/docs/SPECTRAL_EXTRACTION.md),
[M3](../FRELLED%206/docs/SPECTRAL_MEASUREMENTS.md) and the
[reference audit](../FRELLED%206/docs/MIRIAD_REFERENCE_AUDIT.md).

Position fitting uses a raw profile-sum map and Gaussian plus constant. Accepted
positions change Point weights inside the original footprint. Sum/Average retain
original extraction. Default displacement tolerance is three original spatial
pixels radially. Failed fits reject that region. The legacy large-error warning
prints diagnostic measurements at original coordinates but saves no successful
spectrum/AGES product. Hard solver failures remain warning-only.

SciPy MINPACK compatibility is not claimed bit-identical to the historical binary.
Accepted reference spectral differences are 0.000104–0.000361% of peak. Position
fitting requires unrotated spatial axes. Extraction supports orthogonal rotation.
Supported WCS remains separable equatorial three-axis plus singleton axes, with
required beam metadata and circular Point beams. Fits can materialize data in
memory. High-degree polynomial cancellation and unknown historical library versions
remain limitations. The Virgo FITS resides in MiriadReference/Comparisons unchanged.

## Deferred work

M6 provides Blender spectral controls, asynchronous jobs/cancellation, automatic
masks and robust-noise Y Auto. M5 uses displayed min/max plus padding for automatic
Y limits. Future defaults remain Point weighting, automatic profile exclusion with
an editable 50 km/s margin and three-pixel fit tolerance. M7 improved fitting remains
separate. Mask FITS/Make FITS and earlier viewer, regions, maps and catalogues remain
accepted. Sum flux is still a placeholder. Preserve selectable regions and outlines,
preferences, supplied data, legacy sources and User Stuff. External Python remains
authoritative. Follow the Blender workflow before future Blender execution.
