# M5 plotting examples

The launcher uses the latest publication controls. Updated saved plots and details
are in [publication examples](../publication-examples/README.md). The original
PNG/PS files below are preserved from the first M5 implementation.

Double-click [Open_spectra.cmd](Open_spectra.cmd) to open the reference batch in one
separate window. Use the Region selector to switch among the five successful
analyses. The pathological M33TestTwo fit is rejected as before.

Try the Masks, Profile bounds, Baseline, Peak and Widths checkboxes. Set Y minimum
and maximum, then click "Apply Y limits", or restore "Automatic Y limits". The
toolbar provides pan and zoom. "Save As…" offers PNG, Postscript, PDF and SVG with
a destination chooser and overwrite confirmation. Blank/default comments use the
region name. Each region retains its display options while the window is open.

Each launch reruns the accepted analysis into a new `preview-*` Quick job directory.
Quick saves input files and provenance, without saved measurements or spectra.
Closing the plotting window finishes the process. An exit code of 1 is expected
because of the intentionally rejected M33 region.

Prepared files:

- [PNG plots](png/plots), with [Full AGES products](png/Mbspect).
- [Postscript plots](postscript/plots), with [Quick inputs](postscript/Mbspect).
- [Virgo Point PNG](png/plots/VirgoGalaxyTestOne_001.png).
- [Virgo Average PNG](png/plots/VirgoGalaxyTestFour_001.png), showing distinct
  maximised and minimised widths.
- [Saved requests](request.json).

Automatic plots normally go in the inner `FRELLED 6` directory, with region names.
These prepared examples used an explicit destination under each example batch.
Automatic plotting refuses to overwrite an existing plot.

The [M5 report](../../../docs/SPECTRAL_PLOTTING.md) gives CLI usage, presentation
settings, implementation details and checks. Blender spectral controls are M6.
