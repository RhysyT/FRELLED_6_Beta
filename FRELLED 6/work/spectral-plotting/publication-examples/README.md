# M5 publication plotting examples

[Open_spectra.cmd](Open_spectra.cmd) opens the updated window. The original launcher
also uses the latest code. Every launch creates a new Quick job directory.

- All plot text now uses Times New Roman on this Windows installation.
- Major ticks are twice as long, with unlabelled minor ticks on all four sides.
- Ticks point outwards by default. "Internal ticks" switches them inwards.
  The legend clears the ticks by one minor tick length, and the description starts
  directly below the left X-axis endpoint, including with square axes.
- Virgo plots use mJy or mJy/beam, while M33 retains Jy. Limits use the displayed unit.
- Title, Legend and Description have separate toggles. Title uses the input comment
  or falls back to the region name.
- Disable "Fit available space" and set "Axes width/height" to 1 for square axes.
- The Y fields show actual limits on load and after "Automatic Y limits" or Y zoom.

The saved [PNG plots](png/plots) and [Postscript plots](postscript/plots) predate the
tick-direction/description follow-up. Both launchers use the latest code.
For example: [Virgo Point](png/plots/VirgoGalaxyTestOne_001.png) and
[Virgo Average](png/plots/VirgoGalaxyTestFour_001.png).
The pathological M33TestTwo input is deliberately rejected. Five successful regions
appear in the selector. Close the window to finish the worker.

Save As offers PNG, Postscript, PDF and SVG and preserves the displayed options and
axes ratio. Scientific measurements and AGES text remain in their original units.
[Implementation and validation](../../../docs/SPECTRAL_PLOTTING.md).
