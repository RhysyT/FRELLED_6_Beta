# On-demand evidence index

Do not load this evidence tree at startup. CURRENT holds accepted conclusions. Open one relevant report/section or search for the named implementation. Both Astra and Sol can access these links; they are outside routine reading, not hidden or denied.

## Architecture and rendering

[Stage 9 advanced catalogues](../FRELLED%206/docs/ADVANCED_CATALOGUES.md): native large dialogue, five TAP services/eight presets, generic tables, before/after grouped filtering, Text Editor ADQL/joins, typed result/view caches, transactional managed markers, optional cross-batch suppression and identical HTML snapshots. 80 core/46 transport/39 Blender checks, twelve mouse/eight keyboard confirmations, five native ADQL editor checks, seven live Blender RC3 checks and three live cancellation checks passed. Basic regressions remain 17/41/82. All eight live presets returned results with cleanup. Nine live table-search/grouped-agreement/join checks passed. IRSA synchronous comparison remains unverified after gateway timeouts. Evidence and limits are linked in the report. Stage 9 remains open pending Rhys's acceptance.

[Stage 9 catalogue import](../FRELLED%206/docs/QUERY_IMPORT.md): independent **Objects**, additive batches, plain labels with provider metadata, live sizes/positions/colour and all-batch owner controls. [Latest spatial and survey filters](../FRELLED%206/docs/QUERY_FILTERS.md) add TAN TAP polygons, exact WCS footprint clipping, optional SDSS/WISE preferred-name exclusions and ID paging with a 1,000-retained-object owner limit. Rhys accepted large-area imports/live sizes and chose colour across all regional batches and preferred-name filtering. 17 new checks, 41 marker/82 link/22 GUI plus three GUI reopen checks, live polygon/exclusion/ID-continuation queries and the external-worker Blender path passed. Current refinement awaits interactive review; no dense-field benchmark. [Previously accepted external links](../FRELLED%206/docs/QUERY_GUI.md) retain their URLs and behavior. [Network fixes](../FRELLED%206/docs/QUERY_NETWORK.md): bounded transient retries, large NED async paging, explicit page progress, an inactivity watchdog and remote cancellation cleanup. 13 transport/six Blender lifecycle checks passed, the exact failed large query completed with 259 retained objects, and final async import/cancellation confirmed remote deletion.

[Pregenerated segmentation maps](../FRELLED%206/docs/SEGMENTATION.md): categorical FITS masks clipped to selected region bounds, one object per ID and region, shared materials by ID, isosurface shader, scoped ownership/deletion and a confirmation above 5,000 candidate objects. 38 bounded Blender checks including the supplied SoFiA M33 mask window and 61 isosurface regressions passed. Rhys accepted the feature and marked Stage 8 complete on 25 September 2026.

[Scientific image maps](../FRELLED%206/docs/SCIENTIFIC_MAPS.md): integrated flux, peak flux, channel-width-aware velocity and velocity-dispersion maps on packed float textures. Live transfer functions and intensity-dependent transparency, region ownership, transactional replacement and one-unit map/survey stacking. Per-region colour bars follow display controls and rounded major/minor ticks. Colour-bar objects are excluded from independent map visibility button counts. 82 synthetic checks, 27 bounded M33 checks and an inspected two-map Eevee composite with a labelled colour bar passed. Save/reopen and saved-map bar migration are covered. Rhys accepted the regular maps on 24 September 2026.

[Integrated and peak flux contours](../FRELLED%206/docs/FLUX_CONTOURS.md): one curve map per selected region and product, reusing the image-map flux calculations and contour geometry extraction. Multiplicative levels use logarithmic colour positions in Actual or Normalised level space, with a matching bar. Spectral-position colouring gives all levels in one map the same colour and shows at most one whole-cube-height spectral bar across regions. Single-region suppression, WholeCube/Global/selection choice and save/reopen are covered. New Stage 8 map settings default to Jet while retaining saved choices. 48 contour, 17 adaptive-bar, 12 bounded M33, 82 image-map, 61 isosurface and 20 current renzogram checks passed. Five small Eevee renders inspected. Interactive review remains.

[Stage 8 isosurfaces](../FRELLED%206/docs/ISOSURFACES.md): region-bounded marching cubes, per-level colours and transparency, data-level colour bars with renzogram priority, transactional replacement, live appearance/stretch and scoped lifecycle. Follow-up adds legacy-default 0.1 to 1.0 alpha by rank, Clip alpha hiding and real-time face/rim shader. 61 small-FITS checks and 20 renzogram/label regressions passed, plus a 96×96 material-only render. No display-volume import or frame-rate benchmark; interactive nested-surface review pending.

[WholeCube selection outline](../FRELLED%206/work/viewer-checks/wholecube-alignment/checks.json): 24 axes-only checks for exactly one selected, aligned WholeCube; moving, rotating, scaling, vertex edits, visible modifiers or a second WholeCube restore the main box. Shared spectral stretching retains alignment. Geometry match is cached between edits. The earlier 14 [selection checks](../FRELLED%206/work/viewer-checks/wholecube-selection/checks.json) passed too. No volumetric import or render; Rhys accepted the initial visual improvement, edit behaviour awaits review.

[Axes-only stretch controls](../FRELLED%206/work/viewer-checks/axes-only-stretch/checks.json): 14 synthetic FITS assertions verify the Spectral stretch slider and Stretch to cube operator after loading only axes, with display-shape priority preserved. No volumetric import, textures or render.

[Renzograms](../FRELLED%206/docs/RENZOGRAMS.md): accepted single-level channel contours and live appearance. Per-region spectral bars use Coordinates Label size and replace both right-hand main and region-axis labels. Contours are now opaque; all contour transparency controls are removed, isosurface controls retained. [Latest correction](../FRELLED%206/docs/RENZOGRAMS.md#right-hand-label-and-opaque-contour-correction) passed 20 synthetic FITS checks without volumetric import or render. Earlier 40 legend assertions, 72 contour checks and 348 region-axis checks preceded the refinement. [Orbit sanity check](../FRELLED%206/docs/RENZOGRAMS.md#3d-orbit-performance-sanity-check) found no repeated CPU dependency updates; Rhys set aside the perceived slowdown.

[Survey/axes UX refinements](../FRELLED%206/docs/SURVEY_IMAGES.md#ux-refinements--21-september-2026): wire defaults, rear map stacking, cube-axis selection lock, selected-owner survey clearing and retained-operator routing correction. 32 targeted and 64 survey regression checks passed, scalar render inspected. Interactive refinement review pending.

[Survey images backend](../FRELLED%206/docs/SURVEY_IMAGES.md): six built-in surveys, RGB/band controls, native-sampling floor, 4096-side cap and explicit region WCS. Shared external downloads, packed images and live appearance/lifecycle. 47 science, 64 Blender and 9 async checks passed, twelve live cutouts, covered Legacy/orientation checks and final isolated GUI inspection. See report for WCS, memory and test limits.

[Region axes backend](../FRELLED%206/docs/REGION_AXES.md): first functional Stage 8 map, local WCS bounds, fixed XY labels, independent visibility, per-region live appearance/stretch and ownership. 348 bounded M33 checks and 29 cube regression assertions passed. Render inspection complete. Rhys accepted axes without issues.

[Native colour-picker correction](../FRELLED%206/docs/REGION_MAPPING_GUI.md#native-colour-pickers-restored--18-september-2026): full-colour native Region setup/Axes swatches, axes controls on one row, complete RGB/HSV popups. Actual mouse checks confirmed RGB recall across both pickers within a session. Fresh-process RGB default remains unimplemented because native tab state has no exposed Python setting. 123 shell checks passed; isolated GUI evidence under `work/viewer-checks/native-colour/gui/`.

[Region mapping GUI shell](../FRELLED%206/docs/REGION_MAPPING_GUI.md): accepted [design](../FRELLED%206/docs/REGION_MAPPING_PLAN.md), eleven product layouts, saved settings and PLACEHOLDER actions/tooltips. Single-level renzograms, name-independent ownership seam and internal cumulative million-vertex budget helper for future backends. Rhys accepted the GUI on 18 September. Requested Colour scheme/Linear terminology, concise contextual tooltips and RGB axes popup implemented; standing wording rules saved in AGENTS.md. 123 shell checks passed, targeted GUI/RGB inspection completed with documented hover-capture and final swatch-review limits. Scientific features and real product lifecycle remain unimplemented.

[Region setup](../FRELLED%206/docs/REGIONS.md): Stage 7 primitives/Whole Cube, naming, selection/colour/wire/solid, stretching and shape/rotation masks with conflict choices. Initial 48 checks and isolated GUI inspection passed. Rhys's refinement adds compact rows, black/RGB defaults, protected FITS selection, RMB-drag prevention, statistics/text, 2D slice filtering, QuickCat and saved-file launch helpers. Thirty-nine bounded M33 checks and actual isolated 2.7-keymap mouse/GUI/reopen checks passed. Stage 7 complete and accepted; final layout-only polish gives the four bottom-row controls equal widths. Stage 8 analysis is next and remains separate.

[Navigation](../FRELLED%206/docs/NAVIGATION.md): Stage 6 Analysis-source cursor tools, linked Equatorial/Galactic entries, spectral/WCS conversion even with pixel axes, nearest-major-axis peak, view shortcuts and external SIMBAD/Sesame lookup. M33 science/operator/save checks and actual isolated panel/live lookup inspection passed; Stage 6 complete and accepted. Final Centre/Peak coordinate-preservation and return checks passed on M33. Cosmetic/load follow-up adds compact rows, cursor centring and axes-only Material Preview; M33 load checks and isolated panel inspection passed. Pixel-centre mapping, catalogue reference-frame and precision limits are documented.

[FITS Analysis and coordinate axes](../FRELLED%206/docs/ANALYSIS_AXES.md): Stage 5 controls, one-way file ownership, native/spectral/celestial conversions, independent edge crossings and whole-cube axes. September 16 refinements add shorter labels, axes-only Load, fixed 2D/3D layouts, cached Redraw and nearest-boundary 2D RA ticks; M33-only structural/render checks passed; follow-up checks cover Main panel enablement, the real axes-only Load operator, fixed 2D layout and pixel titles. Stage 5 accepted by Rhys on 16 September 2026; Stage 6 navigation is separate. Earlier M33/NGC2903/synthetic science, lifecycle, UI evidence and preference-isolation incident remain documented.

[Optional 2D heightfields](../FRELLED%206/docs/HEIGHTFIELDS.md): single-FITS scope, approved noise scaling and signed transforms, frame/projection lock, bounded rectangular meshes, flat restoration, M33 geometry/lifecycle/UI checks and 81k–4m M33-derived mesh timings. One-million default retained; appearance/functionality accepted. September 15 mapped-slice follow-up reduced M33 ZY background frame updates from 849 to 34 ms with exact slice equality; interactive confirmation pending.

[Live-range log implementation](../FRELLED%206/docs/LIVE_LOG_DISPLAY.md): approved decoding/display split, independent shifted live curves, v6 groups and six-pixel uniforms, fourteen M33 slice renders, two real sampled M33 stack imports/renders, old-viewer/component upgrade and save/reopen. Broad/negative export quantisation limits measured explicitly; no storage-format change.

[Export-dependent log diagnosis](../FRELLED%206/docs/LOG_OFFSET_DIAGNOSIS.md): Rhys accepts the loading shortcuts but keeps Stage 4 open; fixed export-derived offset explains the M33 discrepancy without quantisation. Read-only M33/mathematical checks, proposed decoding/display split, nonpositive-range policy awaiting discussion. No renderer change yet; subsequent data tests restricted to M33.

[Auto import and Quick preview](../FRELLED%206/docs/LOADING_SHORTCUTS.md): Stage 3 closure, Stage 4 four-percentile/default import and shortest-projection preview, retained preview appearances, cancellation/activation rollback, tiny FITS workers, preceding scalar-cache compatibility and actual panel checks. 2D heightfield explicitly deferred.

[Two-file component display](../FRELLED%206/docs/MULTI_COMPONENT_DISPLAY.md): 3D main-opacity/additional-colour pairing, stable file roles, one-companion limit, transactional mode switching, tiny mixed-encoding lifecycle, fourteen Eevee references, independent-volume regression and actual panel inspection. Rhys accepts component functionality. Follow-up removes unwanted tooltip title lines rather than changing descriptions alone.

[NGC2903 basic memory check](../FRELLED%206/docs/NGC2903_MEMORY_CHECK.md): accepted multi-volume functionality, tooltip/help polish, dense cache coverage, actual R32F GPU format, 12-image allocation deltas, bounded VRAM/RAM estimates and explicit stop before full-pair profiling.

[Multi-volume loading refinements and samples](../FRELLED%206/docs/MULTI_VOLUME_REFINEMENTS.md): separate file selection/load, header-only mismatch rejection before export, collapsed defaults, automatic Nx/Nz stretch, four user-facing structured FITS samples, targeted tests and three-source GUI/slice checks.

[Independent multi-volume display](../FRELLED%206/docs/MULTI_VOLUME_DISPLAY.md): selected interleaved implementation in 3D/2D, compact active-entry controls, ownership and staged rebuilds, 40 numerical renders, eight-entry cache checks, migration/cancellation/save tests, M33 panels and bounded NGC2903 subset. The later two-file component implementation is linked above.

[Multi-volume experiments](../FRELLED%206/docs/MULTI_VOLUME_EXPERIMENTS.md): historical Step 1 comparison of separate stacks, interleaved planes and shared shaders; structured 100³ and M33-derived fixtures, loading/FPS/live controls/playback, 200 renders, sampler failure at eight shared volumes, staged rebuild timings and two-source branch proof. Rhys subsequently selected interleaved planes; production implementation is linked above.

[Multi-volume working plan](../FRELLED%206/docs/MULTI_VOLUME_PLAN.md): aligned inputs, independent volume controls, simultaneous 2D overlays, rendering decision, transactional loading and two-file colour/opacity mode. Step 1 results are linked above.

[Native views and voxel coordinates](../FRELLED%206/docs/VOXEL_COORDINATES.md): native Front=sky and Top=XZ, spectral Blender Y, integer image-plane positions with corner-based unit pixels, saved-viewer migration, sparse playback, channel-colour renders and simulated keypad checks. Supersedes the earlier centred/spectral-Z geometry.

[Spectral stretching and velocity colours](../FRELLED%206/docs/SPECTRAL_DISPLAY.md): Stage 3 original-channel UVs, v5 shader/parameter textures, active/inactive saved-viewer migration, 52 numerical renders, M33 interaction and one bounded NGC2903 subset. The subsequent coordinate refinement moves spectral stretching from Blender Z to Y; independent multi-volume implementation is linked above.

[GPU preparation on import](../FRELLED%206/docs/GPU_PREPARATION.md): shared texture uploads and bounded native projection draws, state restoration, M33 first-use timing, GUI cancellation and failure checks. The revised high-level plan is [Roadmap.md](../Roadmap.md).

[Projection switching and panel wording](../FRELLED%206/docs/PROJECTION_SWITCHING.md): object hiding avoids collection dependency-graph churn; bounded M33 old/new switch timings, six-direction render equivalence, lifecycle and UI checks. Astronomer-friendly shading names retain native synchronization.

[Display refinements and responsiveness](../FRELLED%206/docs/DISPLAY_REFINEMENTS.md): compact panels, console output/startup, Show FITS, reversed ranges, shared parameter textures and guarded updates. Matched M33 slider redraw comparison, numerical renders, lifecycle and isolated GUI checks; supersedes the preceding coloured-export option and panel layout.

[Advanced file options and live transfers](../FRELLED%206/docs/ADVANCED_FILE_OPTIONS.md): independent export/import selections, shortest-axis sparse sampling in both modes, compatible cache coverage, live colour/opacity range/log, colour companions and native shading. Numerical, M33 lifecycle/render, bounded NGC2903 GUI evidence; includes the first GUI check's preference-autosave incident and subsequent isolated verification.

[2D viewing](../FRELLED%206/docs/TWO_D_VIEWER.md): same-scene opaque slices, shared image datablocks, independent appearances, timeline/position handlers, on-demand construction and save/reopen. M33 numerical renders, actual GUI playback and rollback checks; no FPS/NGC2903 run.

[Live colours and image reuse](../FRELLED%206/docs/COLOUR_IMAGE_REUSE.md): 27 palettes, M33 range comparisons, opaque shared-image proof, parallel-export parity and process lifecycle tests. M33 only; no new FPS/NGC2903 tests.

Current cache/live-display checks: [viewer usage](../FRELLED%206/docs/BASIC_VIEWER.md), `FRELLED 6/work/viewer-checks/live-controls/checks.json` (cache/math/Eevee alpha and colour), `gui.json` and M33 screenshots. Native close-save bypass was reproduced on a disposable file in `FRELLED 6/work/viewer-checks/close-save/checks.json`; do not confuse it with the successfully routed File-menu Save/Save As operations.

| Question | Evidence |
| --- | --- |
| Why direct construction rather than separate objects/joining? | [NGC2903 comparison](../feasibility/ngc2903_imports/README.md); [M33 comparison](../feasibility/m33_imports/README.md) |
| Why reverse slots? | NGC2903 report and `tools/ngc2903_runtime.py`; original M33 combined files deliberately retain the reverse-angle failure |
| Why no master bank/six pre-reversed objects? | [Reusable-master report](../feasibility/reusable_masters/README.md): controlled diagnostic, 24 renders, four GUI checks |
| Original material acceptance? | [M33 prototype](../feasibility/m33_materials/README.md); Rhys confirmed appearance/rotation |
| Exact timings? | Each experiment's `summary.json`; individual `build-1.json` etc. only to recalculate; master `load-1.json` and `viewport-check.json` separate population from switching |
| Numerical limits? | Reusable-master validation section and `check-*.json`; matching independent planes does not mean exact float64 compositing |
| Dependencies/packaging proposal? | [Environment report](../feasibility/README.md); `feasibility/environment/science-lock.txt`, `installed-versions.txt`, `checks-blender.json` |

CURRENT's old loading figures are derived per run as `import_total - fits_read - transfer_and_quantization - png_generation`, then median of three. This includes Python/setup and loading, excludes saving/startup/first draw. Master cached population includes base opening. Do not subtract separate medians and label it an exact measured median. Master FPS was deliberately not tested. Mains/battery/display caps matter; battery reports are not the final FPS results.

## Legacy migration

| Need | Read/search |
| --- | --- |
| Features and proposed acceptance | [FEATURES.md](../inventory/FEATURES.md): inventory, not port-completion evidence |
| Named scripts/dispatch | [SCRIPT_INDEX.md](../inventory/SCRIPT_INDEX.md), then relevant `inventory/exports/*.py` |
| GUI operators/properties | [UI_INDEX.md](../inventory/UI_INDEX.md), then the specific source |
| Startup/provenance | [Inventory README](../inventory/README.md), `inventory/exports/MainSetup.py` |
| Obsolete scripts/legacy caveats | [Author clarifications](../inventory/AUTHOR_CLARIFICATIONS.md) |
| Legacy FITS→PNG | `FRELLED_v5.0.2_reference/FRELLEDScripts/External_RenderImages.py`, particularly `export()` |
| Asset/export metadata | Relevant `manifest.json`, not all manifests |
| Integrity | `tools/verify_inventory.py`, `inventory/verification.json`: last check passed 49 reference files, four inspection copies, 154 exported texts |

Legacy 5.0.2 is an unreleased development snapshot. It contains 152 main text blocks, including 150 Python files; the old approximate “60 scripts” description is superseded. Layer-based pre-generated planes are historical context, not a requirement to reproduce their constraints. Some `exec`/context workarounds reflect real 2.79 behaviour; check equivalence before simplifying. Ignore `ConverIsosToVR_OLD.py`, `ConvertVolumeToVR_OLD.py`, `TEST_ImportRegionsMenu.py` and `TEST_WriteArraySlice.py`; maintained exports are `ConvertIsosToVR.py` and `ConvertVolumeToVR.py`.

## Deferred and future documentation

[Basic-viewer performance comparison](../FRELLED%206/work/performance-comparison/README.md): user-requested matched NGC2903 tests at opacity 1/.1, before/after unchanged-state-write fix, raw frames, excluded resized trial and limitations. Development source, blends, cache and checks were relocated into the nested `FRELLED 6/`; prototype evidence remains in its original location.

[Parallel conversion research](PARALLELISM.md): official threading/multiprocessing guidance, external-helper recommendation and a proposed OS-bounded test. Historical research; the implemented external-worker tests are now recorded in the colour/image reuse report above.

Deferred: further performance alternatives, live transfer-function storage, maximum-intensity projection, default 2.7 keymap implementation, wheel/extension packaging, large-cube guidance, VR, astroquery and external integrations. Legacy parity remains the long-term scope. Rhys's `User Stuff/` holds personal notes; read only when referenced and do not modify without a request.

[Milestone-three design](../FRELLED%206/docs/MILESTONE_3_DESIGN.md): scope, accepted UI/clipping/update choices, interfaces and six bounded implementation tasks. [Basic viewer delivery](../FRELLED%206/docs/BASIC_VIEWER.md): source, launcher/use, checks now under `FRELLED 6/work/viewer-checks/` and corrected failed attempts. Rhys confirms the GUI, T toggle, both cube loads, progress, opacity, clipping and log display. Old reports stay in place to preserve links; earlier status paragraphs are superseded by CURRENT.

The short instructions/on-demand documents structure follows [official AGENTS.md guidance](https://learn.chatgpt.com/docs/agent-configuration/agents-md). It is a reading convention, not enforced model-specific access control or a guarantee of token use.
