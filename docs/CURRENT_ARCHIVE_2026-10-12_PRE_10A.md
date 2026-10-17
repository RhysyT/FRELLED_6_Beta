# Current handoff — 2026-10-09

## Current scope and next action

Stage 10 **M7 is complete**, as Rhys authorised after the final Pre-Hanning
entry-field refinement on 9 October.
M6 is complete and accepted. M0–M5 and Stage 9 remain accepted. Rhys reduced M7
following a 34-source exercise in `FRELLED_v6.0.0_AGESVC1_Virgo_MbspectTesting.blend`:
no clear unexplained position-fitting failures were found. BadlyNamedGalaxy_007
needed a larger footprint, and BadlyNamedGalaxy_033 is the tail of an outside-cube
parent (NGC 4522). These are Rhys's observations, not independent diagnoses here.
**Position-fitting improvements are deferred** until reproducible unexplained
failures are available. No fitter changes were made.

Next: further Stage 10 work only when Rhys requests it. Continue collecting
reproducible unexplained position-fit failures during normal cataloguing.
Restart the usual viewer launcher for the final controls. Set **Pre-Hanning = 3**
for the usual already smoothed AGES cubes. The default is 0 (none declared).
See the [M7 report](../FRELLED%206/docs/SPECTRAL_M7.md) and
[Miriad Roadmap](MIRIAD_ROADMAP.md). The [pre-M7 handoff](CURRENT_ARCHIVE_2026-10-09_PRE_M7.md)
preserves displaced M6 detail and prior validation links.

## M7 implementation and decisions

Authoritative external source is under the inner `FRELLED 6/viewer/` directory.
`spectrum_worker.py` records readable measurement reports in native status.
`spectrum_job.print_reports`, called by `spectrum_ui.poll_job`, forwards each finished
region once to Blender's terminal. Quick and Full both report measurements, never
the full spectrum. Previously these prints were confined to worker.log. Quick's
scientific files still contain inputs only. Historical AGES Full text is unchanged.

`spectrum_plot.py` adds robust moment 0 labelled "Total flux", peak S/N, integrated
S/N (ALFALFA), maximised W50 line centre, W50 and W20. Values retain measurement
units. The block aligns with the axes' right edge beneath the plot, moving below
the existing description when measured text widths require it. Description toggles
both blocks. Qt resizing, output DPI and fixed axes aspect ratios are handled.

`spectrum_controls.overlaps` still clips projected mesh triangles to the cube-clipped
extraction rectangle. Mask Auto now requires the combined clipped footprint to span
at least **three pixels in both spatial directions**. Exactly three counts. Rhys
explicitly confirmed this interpretation. Manual masks and target-profile exclusion
are unchanged. The criterion uses footprint extents, not area or individual triangles.

Saved `pre_hanning` is a regular integer entry left of Plot, aligned with Width.
0/1 mean no declared prior smoothing. Positive odd values declare one earlier
binomial pass on the current channel grid, without resampling. The soft upper
limit is 15, with no imposed hard upper limit. Adjustment skips even values.
Large-width coefficients are generated without overflowing binomial integers.
The setting does not smooth data.
`spectrum_snr.py` combines the declared and actual mbspect kernels and interpolates
their FWHM. Rhys confirmed this instead of `(N+1)/2` for arbitrary/successive passes.
One width-3 pass gives two channels, two such passes give 8/3 channels. At 5.5 km/s
spacing these are 11 and about 14.67 km/s respectively.

ALFALFA S/N uses velocity-space robust moment 0, maximised W50 and the final spectrum's
baseline RMS, with smoothing bins `min(W50,400)/(2*resolution)`. Local velocity
spacing at the W50 centre comes from WCS. Velocity displays use their convention.
Other displays prefer native velocity, otherwise optical. Native diagnostics record
resolution and convention. Missing RMS, measurable W50, positive robust flux,
convertible WCS or flux-density units produces an unavailable result. No HISTORY
parsing or forced 10 km/s smoothing is performed.

## Checks actually run

**479 checks passed:** 51 M7, 84 controls, 165 plotting, 120 AGES output and
59 background Blender lifecycle/persistence. Coverage includes the supplied S/N
formula and 400 km/s cap, combined kernels, descending axes and physical conversions,
unchanged spectra under declarations, mask threshold, Quick products and once-only
terminal forwarding, footnote placement and Qt visibility. Blender checks cover
saved Pre-Hanning, slider adjustment, snapshot, worker and save/reopen behaviour.
The final entry-field refinement passed **67 M7 and 61 Blender checks**, including
values above 15, a 2049-channel prior kernel, soft-limit metadata and persistence.
Isolated GUI checks exercised the new row, Quick preview, PNG, Move and closure.
Screenshots of the panel, Qt and stacked plot parameters were inspected. Evidence
paths and check incidents are in the M7 report. The AGES run required an approved
sandbox rerun after a temporary-folder access failure. Existing thumbnail-write
warnings did not prevent save/reopen. Earlier blends and user products were preserved.

## Accepted science and remaining limits

Point extraction retains the original rectangle after position fitting. The fitted
coordinates centre the beam weights within it. Width can be immaterial to expected
flux for an ideal beam-shaped unresolved source, but affects noise, fitting and
resolved/confused emission. Width 0 derives positive odd dimensions from the region.
Masks exclude baseline samples, not FITS voxels. Position fitting remains off by
default, with a three-pixel radial tolerance. Rejected fits remain failures. The
legacy large-position-error path offers terminal-only original-position diagnostics.

Pre-Hanning assumes one prior binomial pass without resampling. Unknown instrumental
response, other kernels or multiple earlier passes are not represented. Effective
resolution and generalised ALFALFA S/N depend on that declaration. Existing limits
remain: separable equatorial WCS, beam metadata, circular Point beams, unrotated axes
for fitting, possible FITS materialization and historical library uncertainty. Existing
M2 numerical comparisons remain accepted. Wider UI work and the Sum flux placeholder
remain deferred. User launchers preserve preferences and enable trusted startup.
