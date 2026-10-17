# M7 — Spectral experience refinements

M7 complete on 9 October 2026, as Rhys authorised following the final Pre-Hanning
entry-field refinement. M6 remains accepted. The original proposal to improve
position fitting is deferred, following Rhys's 34-source Virgo exercise in
`FRELLED_v6.0.0_AGESVC1_Virgo_MbspectTesting.blend`. His identified failures have
plausible causes: insufficient fitting footprint for BadlyNamedGalaxy_007 and
out-of-cube parent emission for BadlyNamedGalaxy_033 (NGC 4522). This task did not
independently diagnose those runs or change the position fitter.

## Behaviour

Quick and Full forward each completed region's readable measurements to the
Blender terminal once, including position-fit diagnostics when available. The
worker already printed measurements, but its stdout was redirected to its log.
`spectrum_worker.py` now records the report in native status, and
`spectrum_job.print_reports` forwards it from the UI polling loop. No full spectrum
is printed. Rejected fits retain their existing diagnostic-only status. Quick's
scientific files still contain inputs only. AGES Full formatting is unchanged.

Plots show robust moment 0 as **Total flux**, peak S/N, **Integrated S/N (ALFALFA)**,
maximised W50 line centre, W50 and W20. Units follow the displayed measurements.
The block aligns with the axes' right edge below the plot. Renderer-measured text
widths place it below the existing description when the two blocks would collide.
The Description toggle controls both. Qt resizing, output DPI and fixed axes
aspect ratios are handled without changing the spectrum or automatic Y limits.

Mask Auto still clips projected mesh triangles to the actual extraction rectangle,
including its cube-edge clipping. The combined clipped footprint must span at
least **three pixels in both spatial directions**. Exactly three counts. Narrower
edge intersections are ignored. This is the rule Rhys explicitly confirmed,
measured in cube pixels before display stretching. It measures the combined
footprint's extents, not overlap area or per-triangle width. Manual masks and
independent target-profile exclusion retain their existing behaviour.

## Integrated S/N and declared smoothing

The saved **Pre-Hanning** regular integer entry occupies the left side of the former
Plot row, aligned horizontally with Width. Plot is on the right. Default 0 declares
no prior smoothing. 1 is also the identity. Positive odd lengths declare one previous
binomial smoothing pass without resampling on the current channel grid. The soft
upper limit is 15, with no imposed hard upper limit. Larger values can be typed
directly. Adjustment skips even values. Set 3 for
the usual already Hanning-smoothed AGES cube. It never applies smoothing to data.

The estimator in `viewer/spectrum_snr.py` follows the supplied equation and the
[ALFALFA catalogue definition](https://research.rug.nl/files/76633838/Haynes_2018_ApJ_861_49.pdf):

`S/N = (F_total / W50) * sqrt(min(W50, 400) / (2 * v_res)) / rms`

Flux is in Jy km/s, width/resolution in km/s and RMS in Jy. Using Jy for both
flux density and noise cancels the equation's factor 1000 for mJy conversion.
F_total is robust moment 0, W50 is the maximised width and RMS is the baseline RMS
of the final spectrum after any mbspect Hanning. This is separate from the existing
mean S/N and from the position-fit Gaussian's integrated map flux.

Large-width coefficients are constructed relative to the central binomial
coefficient and normalized, avoiding overflow from large binomial integers.
The effective resolution is the interpolated FWHM of the convolution of the
declared prior kernel and the actual mbspect binomial kernel, multiplied by local
velocity channel spacing at the maximised W50 centre. This method was explicitly
confirmed by Rhys instead of `(N+1)/2` for arbitrary widths. No smoothing gives one
channel. One width-3 pass gives two channels. Two width-3 passes give 8/3 channels,
not four. A 5.5 km/s spacing therefore gives 11 km/s for one pass and approximately
14.67 km/s for two. No HISTORY parsing is attempted.

Physical velocity conversion uses WCS rather than CDELT3 alone. A velocity display
uses its selected convention. Other displays use native velocity when available,
otherwise optical velocity. Channel/frequency/redshift displays require converting
the profile to velocity and evaluating its robust integral there. The new native
measurement records the adopted convention, spacing, resolution and smoothing.
Missing positive baseline RMS, robust flux, measurable W50, convertible WCS or
total flux-density units gives an explicit unavailable result, not a guessed S/N.

Pre-Hanning cannot describe unknown instrumental response, resampling, non-binomial
smoothing or multiple earlier passes. The resolution remains an estimate under
the declared model. ALFALFA's original catalogue uses a 10 km/s resolution and RMS
measured at that resolution. This implementation generalises it using the actual
declared spectrum resolution. It does not force spectra to 10 km/s or correct
measured line widths for instrumental broadening.

## Validation

**479 checks passed:** 51 M7, 84 controls, 165 plotting, 120 AGES output and
59 Blender lifecycle/persistence checks. The M7 checks independently evaluate the
attached formula, its 400 km/s cap, single/successive kernels, ascending/descending
velocity axes, channel/frequency conversions, absent RMS/unsupported units,
unchanged spectra under declarations, overlap threshold in both directions,
triangle clipping, Quick reports/products, once-only forwarding, right alignment,
stacked footnotes and Qt Description visibility.

Evidence:

- [M7 checks and plot screenshots](../work/spectral-m7/checks-d91134914a/checks.json),
  [Qt preview](../work/spectral-m7/checks-d91134914a/qt.png),
  [stacked fitted description](../work/spectral-m7/checks-d91134914a/fitted-stacked.png).
- [84 control checks](../work/spectral-controls/science-f0ef113ebb/checks.json).
- [165 plotting checks](../work/spectral-plotting/checks-d15f0a4e57/checks.json).
- [120 AGES checks](../work/ages-products/checks-3q5n8z5p/checks.json).
- [59 Blender checks](../work/spectral-controls/blender-b0680f29df/checks.json).
- [Isolated Blender GUI state](../work/spectral-controls/gui-m7/checks.json) and
  [new controls](../work/spectral-controls/gui-m7/controls.png).

The final entry-field refinement passed **67 M7 and 61 Blender checks**. These
include compatible small-width coefficients, finite normalized kernels for 17,
101 and 2049, resolution calculation, a typed value of 101, soft/hard RNA limits
and save/reopen. [Final M7 checks](../work/spectral-m7/checks-9d2c699548/checks.json)
and [final Blender checks](../work/spectral-controls/blender-e26ccc5dee/checks.json)
retain this evidence. The [final controls](../work/spectral-controls/gui-m7-entry/controls.png)
and [GUI state](../work/spectral-controls/gui-m7-entry/checks.json) preserve visual
and lifecycle verification separately from the earlier slider version.

An initial footnote-layout change reset fixed axes aspect ratios. It was corrected
and the plotting suite passed. The AGES check required an approved sandbox rerun
after Windows denied a temporary directory. Save/reopen succeeded despite Blender's
existing thumbnail-write warning. GUI preferences were confined to the test's
project-local config. Earlier blends, reference data and user measurements were
not rewritten. GUI checks exercised Quick preview, PNG creation, Move and closure.
Restart the normal viewer to load the final external source. Rhys accepted the
M7 behaviour and authorised completion after the entry-field refinement.
