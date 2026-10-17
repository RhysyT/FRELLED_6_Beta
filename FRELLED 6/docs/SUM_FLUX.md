# Regional Sum flux — 14 October 2026

The three "Sum flux" actions are implemented in external `viewer/flux_sum.py` and
`viewer/flux_sum_science.py`. Validation is recorded below. Rhys's normal-viewer
acceptance of the result-dialog correction is pending. Rhys accepted the scientific
and UX approaches and confirmed console output on 14 October. This completes only the first of the two additional
features requested before Phase 2 cleanup. Neither roadmap was edited.

## Reference and scientific differences

The supplied `FRELLED_v5.0.2_reference/FRELLEDv5.0.2.blend` embeds the original
scripts. Its verbatim inventory exports were consulted:
[Cubes](../../inventory/exports/MakeMap_SumFlux.py),
[Arbitrary](../../inventory/exports/MakeMap_SumFluxArbitrary.py),
[Recalculate](../../inventory/exports/MakeMap_SumFlux5.py) and
[beam factors](../../inventory/exports/SumCorrect.py). The extraction provenance
is in the [inventory README](../../inventory/README.md).

The legacy correction already reads BMAJ/BMIN rather than hardcoding Arecibo.
It assumes Jy and m/s, substitutes default values for missing keywords, and uses
the X pixel increment for both beam dimensions. Its zero-beam comparisons use
strings against floats, so they cannot reliably reject invalid beam values.
The new implementation avoids those limitations without modifying the exports.

For a constant elliptical beam, with BMAJ/BMIN in degrees:

```
Gaussian beam area in pixels = pi * BMAJ * BMIN / (4 * ln(2) * spatial pixel area)
Top-hat beam area in pixels  = pi * BMAJ * BMIN / (4 * spatial pixel area)
Corrected integral          = spectral-width-weighted sum / beam area in pixels
```

The spatial area comes from the celestial WCS determinant and angular units,
including rectangular, rotated and skewed pixels. This uses the projection plane
at the reference pixel, following
[Astropy's documented approximation](https://docs.astropy.org/en/stable/api/astropy.wcs.utils.proj_plane_pixel_area.html).
It does not calculate spherical pixel areas across wide-field projection
distortions. The Gaussian factor matches the
[radio-beam area convention](https://radio-beam.readthedocs.io/en/latest/_modules/radio_beam/beam.html).
The result dialog states the spatial-area convention.

Spectral widths come from the two boundaries of each channel, in the selected
Analysis coordinate convention. Velocity widths use km/s, frequency widths Hz,
and "Pixels" uses channel widths. Negative increments give positive widths.
Optical conversion of frequency cubes can therefore use nonconstant widths.
The current rest frequency and accepted Analysis header edits are honoured.
Width sampling also supports the existing coupled spectral-WCS path.

Jy/beam, mJy/beam and uppercase JY/BEAM retain their flux-density scaling and
remove the beam denominator after correction. Jy and Jy/pix are interpreted as
per-pixel flux densities and are summed without another beam division. K remains
K and is labelled as beam-normalised brightness temperature, without a Jy
conversion. Unrecognised/missing BUNIT is explicitly reported and retained as a
declared/unspecified data unit. M33's original "Data Value" never becomes Jy by
assumption. Beam metadata is independent of the telescope.

Missing, nonfinite, zero or negative BMAJ/BMIN, or invalid celestial WCS, make
beam corrections unavailable. The raw and spectral sums and editable cloud still
remain useful. A BEAMS extension disables constant-header beam correction and
adds a note. Per-channel beam integration is not implemented. No corrected value
is silently produced from a guessed beam. Nonfinite intensities are excluded and
counted. An entirely nonfinite selection, invalid spectral widths for finite
voxels, or numerical overflow reports an error.

## Actions and geometry

"Cubes" uses the evaluated region mesh's axis-aligned bounds, clipped to the
Analysis cube. For rotated or noncuboid objects this is explicitly a bounding-box
measurement. It streams channel sections without loading the full data cube.

"Arbitrary" uses the evaluated mesh, including enabled modifiers and its world
transform. Geometry is converted into native voxel coordinates before tracing,
so spectral stretch does not change membership. This corrects the legacy method's
sampling of integer stretched-world positions, which could map multiple vertices
to one spectral voxel. Spatial centres are x+0.5/y+0.5, spectral centres integer,
consistent with the modern viewer. Surface voxel centres are included.

The legacy algorithm casts positive rays along all three axes, advances a small
distance after each hit, and treats odd hit counts on at least two axes as inside.
This is winding-independent and handles concave/disconnected closed meshes. It
also tolerates some open meshes. Open/non-manifold edges produce a note: large
openings can make volume membership ambiguous. At a missing boundary face the
method has no surface to include. Ray steps adapt to float32 precision at larger
pixel indices, preventing repeated hits on the same face. The 1,000,000-vertex per-product budget is checked
while collecting points. This is not a new large-cube benchmark.

Each region receives a vertex-only mesh with a direct owner pointer and a
"Voxels" visibility button. "Flux voxel map" in the existing dropdown provides
"Generate", "Select" and "Delete". "Generate" is equivalent to "Arbitrary".
"Select" makes the cloud active so normal Tab/Edit Mode and native vertex editing
can be used. It retains selected regions. Arbitrary generation preserves the
original selection and makes the region wireframe so its interior is visible.

Blender 5.2 needs an explicit Object Mode display for isolated mesh vertices.
A GPU point handler shows them with depth testing, selected/unselected colours,
and the current Alt+B clip planes. Edit Mode uses Blender's native vertices.
The mesh remains the authoritative editable geometry. This point display is for
the interactive viewport, not a final-render material. GPU caches and handlers
are cleaned on file loading and unregister. Alt+B filtering is implemented but
was not separately exercised in the GUI check.

"Recalculate" accepts directly selected clouds or clouds of selected regions.
It reads current evaluated vertex positions, rounds to nearest voxels, excludes
nonfinite/outside coordinates, and counts duplicate vertices once. Notes give
the original vertex count, skipped count and duplicate count. Manual object
transforms therefore affect the sampled positions. Changing spectral stretch
preserves the same voxel positions, including flattening to zero and restoring.
As with regions, edits to the collapsed representation are discarded on restore.
Summation requires positive stretch. A wholly outside cloud reports an error.

Generation stages every region before replacing previous clouds. A failure
preserves previous maps and results. Region deletion removes owned clouds, while
renaming retains pointer ownership. Saving and reopening preserves vertices,
owner pointers, visibility and results. Existing clouds are not automatically
regenerated when a region or header changes.

## Results and validation

"Flux results" opens automatically after successful "Cubes", "Arbitrary",
"Recalculate" or voxel-map "Generate" actions. It shows raw sum, spectral integral, Gaussian/top-hat values, voxel
counts, beam area, metadata notes and calculation time. It is available for
selected regions/clouds with saved results. At most two results are shown in one
dialog to keep it usable on a normal monitor. Full results persist as JSON on the
region/cloud and in the existing per-region `Regions/<name>_maps.json` history.
The reopen button below "Sum flux" stays visible and is disabled when no selected
region or cloud has saved results.
The panel gives the Gaussian value (or already summed Jy value), and the console
prints full results. History failure warns without cancelling the calculation.

[tools/check_flux_sum.py](../../tools/check_flux_sum.py) passed **77 assertions**
in background Blender 5.2.1. Evidence is located by
[latest-run.txt](../work/flux-sum/latest-run.txt), with named fixtures, saved viewer,
per-region histories, two real-cube result files and `summary.json` in that run.
Checks cover numerical formulas, signed/nonfinite data, units, channel-edge
widths, header overlays, CD skew, compressed/singleton cubes, analytic tetrahedron,
open/rotated meshes, evaluated modifiers, edit/recalculate counts, zero/stretch
restoration, batch rollback, replacement, owner deletion and registration cycles.
Small central sections of supplied M33 and NGC2903 match independent array sums.
The supplied data and legacy files were not altered.

[tools/review_flux_sum.py](../../tools/review_flux_sum.py) passed **6 native GUI
assertions** using a disposable fixture and isolated preferences. Screenshots
were inspected for [Object Mode points](../work/flux-sum/gui/points-visible.png),
[hidden points](../work/flux-sum/gui/points-hidden.png),
[Edit Mode](../work/flux-sum/gui/points-edit.png) and
[results](../work/flux-sum/gui/flux-results.png). Screenshot pixel differences also
confirm the cyan point overlay is removed by hiding. Results are in
`gui/checks.json` and `gui/pixel-check.json`.

The GUI check caught an initial dialog-context wrapping error, fixed locally in
the new result operator. Its traceback is preserved in
`gui/first-dialog-failure.txt`. A later explanatory pixel-area label is a trivial
text addition after these screenshots. The background save emitted the known
nonfatal thumbnail-cache warning. These tests establish the checked behaviours,
not arbitrary pathological geometry or responsiveness for million-point maps.

## Automatic result-dialog correction — 14 October 2026

Rhys reported correct console output but no result dialog after generation or
summation. The original GUI test invoked the dialog explicitly. Production
calculation actions did not invoke it, and the manual button was conditional on
selection. Successful interactive calculation operators now open results after
the blocking wrapper has restored normal UI state. Background calculations do
not open a dialog. Failed calculations also do not open one. The manual button
stays visible below "Sum flux" and is disabled without saved selected results.

Automatic Cubes/Arbitrary/Generate dialogs use the freshly calculated regional
results even if an older cloud is selected simultaneously. Recalculate uses the
cloud results. No numerical routines changed in this correction.

[tools/review_flux_popup.py](../../tools/review_flux_popup.py) passed **19 native
GUI assertions**, verifying the four actual calculation routes, restored busy
state, result choice, manual reopening and failure behaviour. New evidence is in
`work/flux-sum/gui-autopopup/`, including `checks.json`, `blender.log` and popup
screenshots. Generate, Cubes and the disabled-button screenshots were inspected.
