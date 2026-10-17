# M5 — Spectral plotting outside Blender

Implemented 8 October 2026. M4 was accepted by Rhys after successful catalogue-script
validation. **M5 is complete and accepted by Rhys on 8 October 2026.** He confirmed
that everything works perfectly after the publication refinements and final
tick-direction, legend-spacing and description-anchor changes. Blender controls
and asynchronous Blender job management are M6, to resume in a new conversation.

## Run and review

Use [Open_spectra.cmd](../work/spectral-plotting/examples/Open_spectra.cmd) for the
six historical requests. Five successful results appear in one separate Qt window.
The pathological M33TestTwo fit is rejected and never added to the selector. Each
launch creates a new Quick job folder beside the examples. Close the window to
finish the worker. The expected worker exit code is 1 because one input fails.

Prepared outputs and instructions are in the [example directory](../work/spectral-plotting/examples/README.md).
No dependency installation is needed by the user. The project-local Blender Python
contains Matplotlib 3.11.1 and PySide6/Shiboken6 6.11.2, including Qt Essentials and
Addons. No system Python, PATH, file associations or Blender preferences were changed.
The Qt controls use the DejaVu Sans font already bundled with Matplotlib, which also
renders correctly in offscreen tests without Windows font discovery.
All figure text uses Times New Roman where available, with DejaVu Serif as fallback.
This includes ticks, labels, title, legend, description and numerical offset text.

From the outer project directory:

```powershell
& './blender-5.2.1-windows-x64/5.2/python/bin/python.exe' `
  'FRELLED 6/viewer/spectrum_worker.py' `
  --request 'FRELLED 6/work/spectral-plotting/examples/request.json' `
  --output 'FRELLED 6/work/spectral-plotting/my-new-run' `
  --save-mode quick --plot-mode graphical
```

`--plot-mode` accepts `graphical`, `png`, `postscript`, and `none` (the backward
compatible default). It is independent of `--save-mode diagnostic|quick|full`.
Automatic PNG/Postscript files default to the inner `FRELLED 6` directory, named
`<region>.png` or `<region>.ps`. `--plot-directory` explicitly changes this directory
and the initial graphical Save As destination. The prepared examples use their own
plot directories to preserve earlier products. All job directories must be new.
Automatic files never overwrite existing files. Unsafe filenames and batch filename
collisions are rejected. Save As confirms replacements and offers PNG, Postscript,
PDF and SVG, with the selected format determining the extension.

## Presentation contract

Authoritative files: `viewer/spectrum_plot.py`, `viewer/spectrum_plot_window.py`,
and the adapter in `viewer/spectrum_worker.py`. The scientific modules are unchanged.
The worker passes completed in-memory results directly to the plotter, so Quick
does not need to save a spectrum to preview it. Graphical mode runs in the standalone
worker, outside Blender. One window appears after the batch finishes, with one
selector entry per successful region. The selected result and its name always
change together. Per-region annotation choices and Y limits survive selection
changes during that window's lifetime. Zoom/pan survives annotation toggling.

Dashed vertical lines mark both boundaries of each mask interval. Dotted lines mark
the profile bounds. Peak is a filled circle, maximised 20%/50% width crossings are
open circles, and minimised crossings are crosses. Unavailable measurements produce
no invented markers. The source's emission/absorption choice determines the peak.
All five groups (masks, profile, baseline, peak, widths) have independent toggles.
Title, legend and lower description also have independent visibility toggles.
The title uses the input comment, with the established region-name fallback.
Major ticks are 7 points long (twice the previous default), with unlabelled 4-point
minor ticks. Both sets point outward by default on all four sides. "Internal ticks"
switches both sets inward and is remembered separately for each region. Only
bottom/left major ticks are labelled. The legend has a four-point gap (one minor
tick length) from the ticks, allowing an extra seven points of inset for internal
major ticks. The description starts at the left X-axis endpoint, with its top
56 points below the axes, following the axes when the aspect or canvas size changes.

Recognised Jy and K intensities, including prefixed values and Jy/beam or Jy/pixel,
use adaptive SI prefixes based on the largest absolute displayed sample. Thus the
Virgo examples display mJy or mJy/beam while M33 retains Jy. Unknown units retain
their supplied values and labels. Spectral-axis conventions/units are unchanged.
Scaling is stable while zooming or changing Y limits. All curves, baselines, markers
and limits use the same display factor. Scientific arrays, measurements and AGES
exports retain their original units. The Y entry fields use the labelled display
unit and are populated on load, region changes, automatic limits and toolbar Y zoom.
Native request `ylim` and legacy `yrange` remain in the original result units.

"Axes width/height" sets the physical ratio of the plotting area, independent of
the numerical X/Y units. Disable "Fit available space" and enter 1 for square axes.
The GUI offers ratios 0.1–10. The default fills the available canvas as before.
This ratio applies to Save As too, while the surrounding figure canvas retains its
size. Each region remembers its aspect and visibility choices during the session.

The plotted spectrum is the result's `display` array. For baseline-subtracted
display the baseline guide is zero. For unsubtracted display it is the fitted curve.
Width marker offsets use the baseline at each outer crossing bracket, following
the supplied Fortran's approximation. The peak offset uses its own channel.
Measurements, exports, metadata and numerical arrays are never modified by drawing,
toggling annotations, choosing limits or saving plots. Initial automatic Y limits
use the displayed range plus 10% padding (with a finite constant-spectrum fallback).
The M6 robust-noise Y Auto contract remains future integration work.

Blank/whitespace comments and `Comments ?` show the region name. A custom comment is
the title, while a footer still identifies the region, beam weighting and display
basis. Legacy `comment`, `yrange` and `histo` are read as presentation settings.
Historical `device` is retained as provenance but the explicit new plot mode controls
the backend. Legacy `pstyle1`/`pstyle2` page arrangements are not reproduced.

Native request objects may include a separate `plot` object:

```json
"plot": {
  "comment": "", "masks": true, "profile": true, "baseline": true,
  "peak": true, "widths": true, "ylim": null, "histogram": false,
  "title": true, "legend": true, "description": true, "aspect_ratio": null,
  "internal_ticks": false
}
```

`ylim` is null or `[minimum, maximum]` with finite increasing values. Explicit native
settings override legacy presentation settings. No plot settings enter numerical
extraction. Batch requests put this object on each region.

## Products, failures and provenance

None imports neither Matplotlib nor Qt and creates no plotting directory. Automatic
files use the Agg canvas without importing Qt or pyplot. Graphical imports Qt only
after analysis. Quick still saves inputs/provenance rather than spectrum/measurement
products. An explicitly requested automatic image is an additional plot product.
Full AGES text remains byte-identical to M4 for the reference requests.

Per-region status records the requested plot mode and automatic output path.
If automatic plotting fails, the region fails and subsequent regions continue.
If AGES saving fails after plotting, that invocation's new plot is removed.
Existing plots and existing AGES files are preserved. The file saver renders before
opening its destination and removes newly created partial files on write failure.

AGES provenance records `plotting_performed` true/false for automatic/None modes.
For Graphical it is null, because provenance is written before the preview opens.
`plot-preview-status.json` separately records opening, closed, failed or no successful
regions. A caught Qt startup exception gives exit code 2 while preserving completed
scientific statuses. An abrupt process termination can leave the preview status at
opening. This is not an M6 cancellation protocol.

## Validation actually run

- **165 M5 checks** in `tools/check_spectrum_plot.py`: independently planted emission,
  sloping baseline, raw/residual display, ascending channels and descending frequency,
  absorption, constant spectra, unavailable annotations, all five independent toggles,
  exact bounds and marker offsets, custom/default comments, units, invalid Y limits,
  preserved arrays/measurements/provenance, all four save signatures and overwrite
  refusal, Save As format/cancellation/replacement, collisions and rollback, Qt region
  changes, and PNG/Postscript worker continuation after a failed region.
  The publication additions check fonts on all figure text, tick lengths/sides,
  unlabelled minor ticks, independent decoration visibility, SI scaling and existing
  prefixes, square/0.5/2 physical aspect ratios, scaled manual/automatic Y fields,
  per-region aspect restoration, unchanged measurements/arrays and all save formats.
  The tick-layout follow-up checks both directions, the default, per-region Qt state,
  exact legend clearance and description alignment for automatic, square and 2:1 axes.
  [Internal-tick export](../work/spectral-plotting/checks-df6d59051a/tick-layout-internal.png),
  [external-tick export](../work/spectral-plotting/checks-df6d59051a/tick-layout-external.png)
  and the offscreen control screenshot were visually inspected.
- None was exercised through real extraction with an import hook prohibiting all
  Matplotlib/PySide6 imports. Automatic files also imported neither Qt nor pyplot.
- Real Windows desktop test (`tools/check_spectrum_plot_window.py --desktop`): actual
  Graphical worker, exposed window, five region selections, event loop, Quick products
  and closure. Repeated after the publication refinements.
  [Desktop screenshot before the tick-layout follow-up](../work/spectral-plotting/desktop-4522c2d62f/window.png).
  The terminal reported one Python garbage-collection ResourceWarning at interpreter
  shutdown after checks passed. There was no failed preview or surviving task window.
- **120 M4 AGES checks and 32 failure-reporting checks** passed. Their existing
  `tempfile.mkdtemp` paths reproduced Windows sandbox access failures, then passed
  with approved execution outside the sandbox. No old directory ACLs were changed.
- Five actual references rendered as PNG/Full and PS/Quick. Rejected M33 produced
  no plot in either batch. All ten Full input/logspec text files compare byte-for-byte
  equal to the accepted M4 example files. No numerical source changes required M2/M3
  benchmarks to be repeated.

Evidence: [M5 check record](../work/spectral-plotting/checks-df6d59051a/checks.json),
[desktop event-loop record](../work/spectral-plotting/desktop-4522c2d62f/window-checks.json),
[PNG batch](../work/spectral-plotting/publication-examples/png/status.json),
[Postscript batch](../work/spectral-plotting/publication-examples/postscript/status.json).
The original 111-check record and initial plot examples remain preserved.
The Qt screenshot and representative Virgo PNG were visually inspected. Postscript
was verified by successful rendering, signatures and contents, not by printing.
No Blender execution or master-blend update was needed. Rhys completed interactive
and visual acceptance on 8 October 2026, satisfying the M5 gate.
