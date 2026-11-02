# Initial Millennium TOPCAT diagnosis — 2 November 2026 (before recovery fix)

Historical diagnosis. [Current implementation and test files](README.md).

Rhys reports that the original approximately nine-million-particle Millennium
table eventually loads and plays smoothly. Loading speed is deferred. The earlier
rough ten-million-particle guidance is not an established rendering limit.

Only `MilleniumSimplified_2.fits` and `MilleniumSimplified_2.txt` were read for
this diagnosis. The original large ASCII and larger simplified text table were
not opened. Inputs remained unchanged under the external
`User Stuff/ParticleTests/Millenium Simulation/croton_etal.BVRIK.ascii/` directory.

Both smaller files contain **2,763,275 rows** and the same four columns:
`x`, `y`, `z`, `MagB`. Coordinates span approximately 0–500 on each axis.
All values pass the existing finite-number validation. Every magnitude is
negative, ranging from −25.9808769 to −15.6000023. The formats agree in row count,
column labels, first row and per-column extrema.

The accepted Stage 24 four-column fallback in `particles.set_columns` chooses
column four for size. Consequently `particle_runtime.packed` rejects both files
with **“Particle radii must be non-negative.”** The failed load unloads the
component. Changing “Size column” to “Custom”, even with size 5, does not recover
it: appearance edits call `update`, which returns when there is no runtime entry.
An explicit **“Reload particle source”** after choosing “Custom” retains the
choice and allows the runtime load to complete.

Background Blender 5.2.1 checks reproduced this full sequence for each smaller
file using the actual reader, column-default assignment, load failure, property
callbacks and runtime reload. After reload each component reported 2,763,275
particles and empty status. All packed positions matched `(x,z,y)` numerically,
all radii equalled the selected custom size, and opacity was 1 throughout.
[Detailed results](diagnosis.json). The read data was reused for the reload to
avoid unnecessary repeated parsing. This check did not exercise the worker or
draw a viewport, so visual confirmation remains with Rhys. No performance
benchmark or runtime code change was made. The larger simplified file was not
tested, and its behaviour is not established here.

The isolated configuration and disposable diagnosis script/output used
`work/check_millennium_small.py` and an explicit `FRELLED_WORK_DIR` beneath the
session's permitted visualization directory. No project, template or preference
file was saved.
