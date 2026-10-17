# Region axes — first Stage 8 backend (18 September 2026)

Restart the maintained launcher. Select regions, choose **FITS Analysis → Region mapping → Axes**, then **Generate**. Each region receives a separate enclosing box aligned with the FITS pixel axes. Rotations and actual mesh vertices contribute to its bounds. No clipping to the Analysis cube is imposed. Applied mesh edits are allowed, but active modifiers and zero-volume bounds are rejected.

Axes use the current Analysis FITS, sky frame, rest frequency and spectral convention. They reuse `coordinates.build_model` with explicit local bounds and the XY projection's existing pixel offsets. A box encloses the region in 3D. Sky labels always face the native XY/Front view, and spectral depth labels retain the cube renderer's fixed depth plane. Orbit and 2D projection changes do not reorient these labels.

**Generate captures an extent and coordinate snapshot.** Generate again after changing region geometry or Analysis settings. All selected regions are staged before replacement. A failure discards staging and retains previous maps. Spectral stretch updates all region axes immediately, including collapse to zero and restoration. Generation requires positive stretch. No FITS intensities are read.

Text size, line width and colour update axes belonging to selected regions. Each map stores its own appearance. Defaults apply to future maps. Line width .1 matches the existing cube axes' relative width. Label/tick dimensions scale with region sky extent. Visibility is independent of Coordinates "Hide", FITS visibility, and region slice filtering. The visibility button addresses selected owners even if Axes is not the current product. Mixed visibility shows all. Select reveals matching maps, clears unrelated selection, retains selected owners and makes a map member active. Delete removes only owned axes. Other mapping actions remain placeholders.

Ownership uses Blender object pointers, independent of names. Re-generation replaces the matching region's complete collection. Region setup Delete also removes its axes. Native region removal hides orphan axes on the viewer timer and retains their data for possible undo. An unlinked/relinked owner restores visibility. Retained orphan data can be removed through the Outliner. Native region duplicates are separate owners and acquire maps only on Generate. The mapping operator participates in Blender undo, but actual interactive undo/redo has not been tested.

## Small coordinate ranges

The existing formatter already chooses finer angular tick intervals below one arcsecond and increases the fractional seconds precision (up to nine decimal places). Small extents do not trigger a pixel fallback. Pixels are used when explicitly selected or when the relevant WCS is unavailable. M33-derived sub-milliarcsecond patches produced distinct sexagesimal labels in numerical checks. This does not establish physical WCS accuracy at those scales, or readable typography at every aspect ratio. Very long labels may require reducing Text size. No new scientific precision policy was introduced.

## Implementation and validation

- `viewer/region_axes.py`: bounded WCS generation, region association, staging/replacement, appearance, selection, deletion, visibility and orphan handling.
- `viewer/coordinates.py`: optional bounds/projection arguments, unchanged defaults for cube axes.
- `viewer/axes.py`: shared drawing routine and fixed-XY allocation option.
- `viewer/mapping.py`: Axes actions, functional tooltips and colour alias, saved settings, visibility state and help. Other backends retain placeholders.
- `viewer/ui.py`, `analysis.py`, `regions.py`, `runtime.py`: stretch, reopen, owner deletion and native-orphan integration.

`tools/check_region_axes.py` passed **348 checks** in background Blender 5.2.1 with M33. Most are individual numerical tick checks. Behaviour checks include rotated bounds, ownership/rename, stretch/zero restoration, global Hide independence, zero-stretch visibility icon, live appearance, selection scope, multiple regions, replacement, mixed visibility, staged failure rollback, pixel convention, sub-milliarcsecond labels, unlink/relink, Select/Delete, save/reopen, region removal and registration. A Cycles XY render was inspected. First harness execution used an invalid region name and was corrected to the required numbered format. The initial render exposed the region because its normal visibility handler restored it, so the render harness subsequently excluded the region collection.

`tools/check_region_axes_cube_regression.py` reuses the existing Stage 5 refinement harness with a new output directory. **29 assertions passed**, covering cached redraw, fixed views, stretching, nearest-boundary RA, sparse indices, pixel titles and axes-only Load. Three regression renders were generated, and the XZ-low image was inspected. Evidence is under `work/viewer-checks/region-axes/`, including `checks.json`, `xy.png`, a disposable saved blend and `cube-regression/`.

No interactive GUI/undo test, NGC2903 check or large-region-count performance benchmark was run. The master blend, supplied data, exporter, historical evidence and normal preferences were not modified. Next: Rhys's incremental interactive review of Axes only.
