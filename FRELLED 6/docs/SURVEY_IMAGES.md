# Survey images — Stage 8 backend, 18 September 2026

Implemented for Rhys's interactive review. Restart the maintained launcher, select regions, choose **Region mapping → Survey image**, choose a survey and RGB or Single band, then **Generate**. No master blend rebuild is needed.

## Behaviour

- Built-in surveys: SDSS DR9, Legacy Surveys DR10, GALEX GR6/7, Pan-STARRS DR1, DSS2 and 2MASS. All six have RGB composites and scalar-band products. Single-band mode exposes a band dropdown. Exact dataset IDs and nominal native sampling live in `viewer/survey_catalog.py`.
- Bands: SDSS u/g/r/i/z, Legacy g/r/i/z, GALEX FUV/NUV, Pan-STARRS g/r/i/z/y, DSS2 Blue/Red/Near-infrared, and 2MASS J/H/Ks (the service calls Ks K). Coverage varies by band and release. Custom HiPS retains its ID/URL field. Its requested format is checked against remote metadata when generating.
- Each region receives a rectangular map covering its enclosing XY footprint. Rotation/mesh edits contribute to the enclosing bounds, as with region axes. This is a footprint image, not a mask clipped to an arbitrary region shape. Images lie at the rear (highest Blender Y) spectral boundary, facing the XY/Front view. Additional planar maps are spaced by one Blender unit, with surveys behind other planar maps. Spectral stretching moves the boundary while retaining that spacing, including collapse to zero and restoration.
- Generation captures region geometry and Analysis WCS. Generate again after moving/reshaping a region or changing the Analysis source. The Analysis sky-coordinate display choice does not change the underlying celestial alignment. Ordinary rotations, skew and longitude wrap are handled by the explicit WCS.
- Sampling is no finer than the maximum of the nominal native image sampling, a coarser source scale recorded in product metadata, and the finest available HiPS hierarchy sampling. Both dimensions are capped at 4096 pixels. Larger fields retain their footprint with coarser sampling. Dimensions are rounded down so rounding cannot request finer sampling. A footprint smaller than one native pixel is padded symmetrically to one pixel.
- There is no manual image-size control. User-customisable resolution remains deferred to Phase 5. Existing saved placeholder size values are retained but ignored.
- Generate runs a contained external worker and processes region downloads sequentially. A Cancel download button stops it. Previous maps remain until the entire requested replacement set has been constructed. Changed regions or a changed Analysis source cause stale results to be rejected. Network failures are reported rather than turned into blank images.
- Survey/band variants coexist. Generating Legacy g replaces Legacy g for selected owners, retaining their other variants. Select reveals matching maps and retains owner selection. Delete removes the chosen survey/band variant for selected regions. Region setup Delete also removes owned survey maps. Visibility buttons act independently of Coordinates Hide, FITS visibility and region slice visibility. Narrow panels use short visibility captions, with the full variant in the tooltip.
- Brightness, Contrast, Colour scheme and Opacity affect matching survey/band maps for selected regions without downloading again. RGB uses the survey's existing composite. Scalar FITS starts with 0.5/99.5 finite percentiles for display, keeps outliers outside 0–1 in a float texture, and applies brightness/contrast before the colour scheme. The original scalar FITS remains in the download cache. Invalid scalar pixels have zero alpha. Completely uncovered scalar maps are blank and reported in the completion message.
- Images and colour-scheme textures are packed in the saved blend. Drawing saved maps does not require network access or the loose download cache. Per-map appearance and provenance are saved. Native owner deletion hides orphan maps while retaining their data for possible undo, matching the axes policy.

## Geometry and data limits

The source must currently be a three-dimensional Analysis FITS with celestial coordinates on pixel axes X/Y and independent of the spectral pixel axis. Distortion-table/SIP and spectrally coupled sky WCS are rejected, rather than approximated silently. Four-dimensional singleton-axis FITS are not supported by this backend yet. Region modifiers must be applied before generation. Positive spectral stretch is required when generating, as region pixel bounds cannot be recovered from collapsed geometry.

The request WCS follows the existing XY half-pixel convention. Its 9×9 corner/edge/interior comparison must agree with the Analysis footprint within 0.1 output pixel. Downloaded scalar FITS receives a separate returned-WCS check. This verifies image placement, not the physical astrometric accuracy of the surveys or the supplied cube. RGB lacks a returned FITS header, so it uses the same explicit requested WCS, with orientation checked independently against a corresponding FITS band.

The 4096-side cap limits each image, not the sum of many retained maps. A maximum-size scalar Blender float RGBA image alone needs 256 MiB before working/GPU copies. No many-region or maximum-size download benchmark was run. HTTP response size and duration are bounded. Exact-key caching validates dimensions/WCS before reuse. Cached metadata expires after seven days. Work files live in `work/survey-jobs/` and `work/survey-cache/`; there is no automatic cache pruning. Force-cancelled downloads can leave partial cache files, but these are never treated as completed images.

## Implementation

- `viewer/survey_catalog.py`: built-in capabilities, exact IDs, band enums and native scale defaults.
- `viewer/survey_science.py`: celestial-WCS eligibility, conservative sampling, exact crop/rescale WCS and numerical alignment validation.
- `viewer/survey_worker.py`: bounded HTTP, metadata, mirror fallback, cache and FITS/PNG validation. No Blender imports.
- `viewer/surveys.py`: worker ownership/cancellation, transactional construction, packed RGB/float textures, live shader appearance, geometry, selection, visibility and deletion.
- `viewer/mapping.py`: controls, dynamic band dropdowns, functional actions/tooltips and narrow-panel labels.
- Registration, load/unregister/exit cancellation, stretching and region deletion integrate through `__init__.py`, `runtime.py`, `analysis.py`, `ui.py` and `regions.py`.

Meshes use four vertices per map and pass the existing per-product mesh budget helper. Maps use direct owner pointers rather than names. Completed generation has an undoable operator. GUI undo/redo was exercised with explicit memory-undo checkpoints around Delete, not a comprehensive asynchronous Generate undo stress test.

## Checks actually run

Evidence: `work/viewer-checks/surveys/`.

1. `tools/check_surveys_science.py`: **47 checks passed**. Synthetic equatorial, rotated, longitude-wrap and Galactic WCS, native scale floors, 4096-side/aspect cap, tiny-footprint padding, scalar validity, empty coverage and wrong returned WCS. All use small local FITS fixtures.
2. `tools/check_surveys_blender.py`: **64 checks passed**. Float pixels and alpha, UV orientation, bounds, live controls, selected-owner scoping, all band enum choices, conditional panels, visibility, stretching through zero, pointer rename, multiple variants, transactional failure cleanup, stale geometry, precise replacement, packed-image save/reopen, orphan hide/restore, Select/Delete, owner deletion and re-registration. Scalar render inspected.
3. Twelve live cutouts: **RGB plus the first listed band for every built-in survey** passed HTTP/dimension/format checks. Scalar returned-WCS errors were below 6e-10 output pixel for the small test field. Other bands were checked as enum/catalogue entries, not all downloaded. Initial Legacy g coverage was empty at the chosen field, exercising valid no-coverage handling. A second field returned finite Legacy g data.
4. `tools/check_surveys_live_details.py`: the same SDSS u field fetched as PNG and FITS gave **0.999872 correlation** after the expected top-to-bottom PNG reversal (0.665529 without reversal). This independently checks raster/FITS orientation. The covered Legacy test also passed.
5. `tools/check_surveys_async.py`: **9 checks passed** using the real contained external process and Generate/poll/commit path, packed RGB, cancellation, stale-result preservation, cache reuse and unregister cancellation. The initial stale-result check exposed an unnecessarily verbose operator traceback, which was replaced with a concise status message and rechecked.
6. `tools/check_surveys_gui.py`: actual SDSS RGB and DSS2 single-band panels/images inspected in an asserted isolated config, with preference autosaving disabled. Explicit undo/redo checkpoints restored/deleted map resources. A second GUI run verified corrected narrow labels and band/colour controls. Final screenshots: `gui/rgb.png`, `gui/band.png`.
7. Twelve cached product metadata sampling floors checked, including coarser source-scale overrides. M33 whole-cube grid produced **4096×3686**, preserving bounds with about **3.44e-11 pixel** numerical alignment error. This was a grid calculation, not a full-size download.
8. **348 existing region-axes checks passed** after integration. Viewer Python syntax checks passed. The exporter, master blend, supplied FITS files and normal Blender preferences were not modified.

## UX refinements — 21 September 2026

Rhys accepts image retrieval. The follow-up implements WholeCube wire defaults, wire display for every owner after successful survey generation, rear-plane stacking, unselectable main axes, conditional **Clear all surveys**, and survey/axes action routing independent of retained Blender operator properties. Generate/Select/Delete use the current dropdown. Visibility buttons alone use explicit product/variant targets. Clear removes all variants for selected owners, keeps their axes and unselected owners' maps, and cancels an overlapping pending download. It appears when selected owners collectively have more than one survey image. Its tooltip is “Delete all external survey images for the selected object”.

Main axes receive their selection lock when created; saved main axes upgrade once on update. Region axes remain selectable. Saved survey planes upgrade from their recorded region bounds. Restart the maintained launcher to load the updated external source.

`viewer/map_layers.py` defines the convention for future planar backends: opt in with `frelled_map_plane=True`, store the unstretched rear boundary in `frelled_map_depth`, and place mesh vertices at local Y=0. Restacking groups by region and product/variant, puts survey variants last, and adds one world-space Blender unit per map. Axes, renzograms and isosurfaces stay in place. Future planar backends must call restacking after their generation/deletion. Other scientific map backends remain placeholders.

Validation: `tools/check_mapping_refinements.py` passed **32** offline Blender checks covering defaults, multi-owner commit/failure, placement/stretch/migration, future contour ordering, in-place exclusions, survey-first axes Generate/Delete with deliberately stale properties, reverse routing, main/region selection, conditional button/tooltip, clear scoping and save/reopen. The existing survey Blender harness passed **64** checks with the new depth property, and its scalar render was inspected. Evidence is in `work/viewer-checks/mapping-refinements/`, including `survey-regression/`. An initial regression-harness relative output path failed at render saving, was corrected to an absolute path, and the entire harness passed on rerun. This pass did not repeat live downloads or interactive GUI testing. Next: Rhys's interactive refinement review.

## Service references

[Dataset catalogue](https://aladin.cds.unistra.fr/hips/list), [HiPS2FITS API](https://alasky.cds.unistra.fr/hips-image-services/hips2fits), and [planning/source-scale references](SURVEY_IMAGE_RESEARCH.md). Per-map provenance includes the exact HiPS identifier, service, release metadata, attribution, requested WCS, Analysis identity, bounds, actual dimensions and sampling.
