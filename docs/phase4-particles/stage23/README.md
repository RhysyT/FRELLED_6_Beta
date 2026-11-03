# Stage 22 completion — Custom particle size by default

26 October 2026. Rhys accepted the particle/vector implementation after practical
review and requested this final default change to complete Stage 22.
The earlier Stage 23 label was a conversation typo. This report's directory and
the existing commit message retain that label. Stage 23 has not started.

New particle sources now default "Size column" to "Custom", for N-body, SPH and
vector-enabled components alike. Column four is no longer automatically treated
as a radius. Displacement tables with negative dx values therefore load before
enabling vectors. Users can still select a radius column and multiplier manually.
Explicitly selected negative radii still report an error.

The earlier vector-toggle workaround that forced column four back to "Custom"
was removed. Toggling vectors now preserves manual size choices. Reloading an
unchanged source and reopening a saved project retain existing explicit choices.
Selecting a new source resets its column choices to "Custom" as usual.

Only `viewer/particles.py` changed in production. Maintained checks were adapted
to select radius columns explicitly where they test column sizing. Historical
GUI scaffolds and demonstration tools were preserved.

Three focused background regression entries passed, **129 checks total**:

- [Stage 20 refinements](particle-checks.json): 26, including the new default,
  manual column selection/multipliers, variable-count frames and saved choices.
- [Stage 21 SPH](sph-checks.json): 35, including safe loading of a negative fourth
  column and rejection when that column is explicitly selected as radius.
- [Stage 22 vectors](vector-checks.json): 68, including displacement-table loading
  before enabling vectors, plus the existing ownership/animation/lifecycle checks.

[Aggregate run](run.json): `../User Stuff/Testing/Runs/5e3e827694e7/`.
The maintained Stage 20 N-body default assertion was also updated, but that entry
was not rerun because it regenerates its large demonstration sequence prerequisite.
The full suite and GUI checks were not rerun for this default-only change.
No new practical demos or screenshots were produced. The existing regression
scripts used only their disposable test fixtures and save/reopen projects.

Stage 22 is complete with the requested default implemented and checked. No later
stage was started.
