# Physical region axes — 23 October 2026

This implements Rhys's final assigned Phase 3 feature, pending manual review.
The earlier six Stage 17 refinements have passed Rhys's manual review.
His initial physical-axis review led to the [performance and compact-control
refinements](refinements/README.md), which hold the latest checks and screenshots.

## Controls and behaviour

In "Region mapping", choose "Axes" and select "WCS" or "Physical". Both modes
show the distance, distance units, "Systemic" and H0 controls above
"Use Analysis (or physical) coordinates and tick conventions". Irrelevant
controls are disabled. H0 is always in km/s/Mpc and defaults to 71.

"Generate" applies these coordinate settings to the selected regions. WCS
remains the default. Physical mode changes only the spatial coordinates. The
spectral axis retains the selected Analysis coordinates, including pixel
coordinates if requested there. Appearance controls still update existing axes.
"Redraw" retains the applied coordinate settings and reorients selected axes.

With "Systemic" off, enter a positive distance in pc, kpc, Mpc or Gpc.
With it on, the distance is D = cz/H0, where z is obtained by converting the
region centre's spectral coordinate to observed frequency and comparing with
the Analysis rest frequency. This gives the same distance for equivalent radio,
optical, relativistic, frequency, wavelength and redshift representations. It
does not use a radio-convention velocity directly as cz. A non-positive or
undefined Hubble distance produces an error and retains existing axes. Nearby
blueshifted M33 therefore requires an entered distance.

Spatial values are signed east/north angular offsets multiplied by distance
(radians times distance). The origin is the centre of the region's axes bounds.
The sky-offset frame follows the chosen Analysis sky system. RA wrapping and
the declination-dependent longitude scale are handled by a cached spherical
rotation checked against Astropy's sky-offset transformation, rather than
subtracting RA and Dec directly.
The existing per-projection half-pixel convention is retained, with a zero
spatial origin at the bounds centre in each projection. The systemic calculation
uses the default XY centre convention. Spatial labels automatically share pc,
kpc, Mpc or Gpc units chosen from their maximum extent across all projections.
These label units are independent of the entered distance units.

The implemented distance estimate is the low-redshift Hubble relation. There
are no cosmological angular-diameter distance corrections or peculiar-velocity
corrections. The spectral axis does not become a physical depth axis.

Applied distances, inputs and offset units are stored in each region's axes
model. The controls and applied snapshots survive saving/reopening. Map histories
capture the new input settings. No animation schema or unrelated map controls
were changed. Existing physical snapshots remain readable without recalculating
their science on ordinary appearance updates.

## Implementation

- `viewer/physical_axes.py`: pure scientific adapter, distance calculation,
  common output units and spherical offsets.
- `viewer/coordinates.py`: optional physical adapter through the existing tick
  solver. Ordinary WCS construction takes its previous path.
- `viewer/mapping.py`, `region_axes.py`, `region_history.py`: controls, generation,
  saved snapshot upgrade compatibility and history fields.

Primary API references: [Astropy spherical offsets and sky-offset frames](https://docs.astropy.org/en/stable/coordinates/matchsep.html)
and [spectral Doppler equivalencies](https://docs.astropy.org/en/stable/units/equivalencies.html).
The small-angle scale and D = cz/H0 are explicit choices of this implementation.

## Validation

The initial `tools/check_physical_region_axes.py` passed 55 checks in Blender 5.2.1. Supplied
M33 exercised ordinary generation and regeneration. Small generated WCS fixtures
covered rotated coordinates crossing RA zero at Dec 75 degrees, an independent
spherical-rotation calculation of tick positions, XY/XZ/ZY zero points and
identical spectral world ticks, signed spatial ticks, all input/output units,
linear distance scaling, Galactic coordinates, pixel spectral labels, seven
Analysis conventions, six additional native spectral WCS types, inverse H0
scaling, missing WCS, invalid distances/H0 and M33's negative systemic velocity.
Selection scope, preservation on failed generation, WCS regeneration, histories
and saving through `viewer.saving.save_project` were also checked.

The earlier 34 Stage 17 refinement checks passed again after the coordinate
implementation. Broad science/performance/provider suites were not rerun.

The initial `tools/review_physical_region_axes.py` passed seven checks covering saved settings/snapshot/orientation
reopening, redraw after reopening, native XZ redraw and the three control states.
Selected native screenshots were inspected for physical labels, world spectral
labels and control availability. Review-only panel filtering is not saved.
Mouse clicks, undo/redo and animation generation were not separately tested.

Initial harness corrections fixed a malformed test tuple and a strict equality
comparison against Blender's single-precision distance property. GUI captures
needed explicit area repainting between programmatic control changes. An
attempted redraw timer disturbed the viewport context, so it was removed.
These were test-harness changes, not product fixes.

Disposable fixtures and logs use `viewer.work_paths` under
`%TEMP%/FRELLED-stage17/Physical region axes/`. The isolated Blender config is
under `%TEMP%/FRELLED-stage17/config/`. The retained evidence below excludes FITS,
blend files and project products. Normal Blender preferences were not saved.

- [Numerical/lifecycle checks](checks.json) and [native GUI checks](gui-checks.json)
- [Manual distance and physical offsets](physical-manual.png)
- [Systemic distance controls](physical-systemic-controls.png)
- [WCS controls](wcs-controls.png)
- [XZ physical spatial offsets with world spectral labels](physical-xz.png)
