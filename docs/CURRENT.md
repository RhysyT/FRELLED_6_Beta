# Current handoff — 2026-10-23

## Current scope and next action

Phase 2 and Phase 3 [project-owned assets](../FRELLED%206/docs/PHASE3_PROJECT_ASSETS.md)
are accepted. Work remains local on `phase3-project-assets`, with no Phase 3 push.
`phase3-project-assets-v1` retains the storage baseline. Stages 11-14 and Region
clip are accepted. Backup details remain in [LOCAL_GIT.md](LOCAL_GIT.md).
Stages 15 and 16 are accepted. Rhys declared Stage 16 complete after reviewing
the scripted animation workflows and revising the guide and template comments.
Rhys accepted the six initial Stage 17 refinements after manual review.
The final assigned Phase 3 feature, physical region axes, is implemented and
awaits his review. Stage 17/Phase 3 completion has not yet been confirmed.
Cache UI remains unimplemented.

## Stage 17 initial refinements

[Initial refinements](stage17-refinements/README.md) add selected-region axes
to "Redraw", retaining XY for new axes and the last orientation for unselected
regions. Older XY-only snapshots upgrade on demand. Both RA rows rotate if
either has less than one zero-character gap. Spectral "Width" mentions position
fitting. Empty manual masks show a native example placeholder. Spectral plot
values use grouped decimals between 0.001 and one million inclusive. Internal
font reset is available beside the font label and inside the font browser.
The browser reset also closes the chooser.

34 focused Blender checks and four native GUI check groups passed, followed by
Rhys's acceptance. The 34 checks passed again after adding physical axes.

## Physical region axes

[Physical axes](physical-region-axes/README.md) adds WCS/Physical, manual distance
and pc/kpc/Mpc/Gpc units, "Systemic", and H0 (71 km/s/Mpc). Irrelevant controls
remain visible but disabled. "Generate" applies spatial offsets from the region
centre, using spherical sky offsets times distance and automatic output units.
Spectral axes retain Analysis coordinates. "Systemic" uses D = cz/H0 after
converting the centre spectral coordinate to redshift. It requires a positive
distance. Manual distances support blueshifted regions. No cosmological or
peculiar-velocity correction is applied. Applied inputs survive redraw and saves.

[Refinements](physical-region-axes/refinements/README.md) replace repeated Astropy
frame construction with a cached spherical rotation. Profiled M33 generation
fell from 18.55 to 0.77 seconds (WCS 0.44). Live medians were 0.54/0.30 seconds.
The controls share one row. Regeneration guidance moved to the mode tooltip.
62 numerical/lifecycle checks passed, including direct Astropy comparisons and
identical spectral ticks. Nine native GUI checks passed, with controls inspected
at normal sidebar width. Undo/redo, animation and broad suites were not separately
tested. Rhys's review of these refinements is the next action.

## Stage 16 display animation

[Display animation and scripting](../FRELLED%206/docs/FIGURES_STAGE16.md) uses
`viewer/display_animation.py`, its setup/frame/worker modules and `frelled_animation/`.
Prepare/Run/Cancel retain independent animation/slice time. Packages share assets
and rebase with saves. Changes require preparation again. Opening never renders.
Windows and graphics are required. Version 2 uses ratios for log-selected limits
and Multiply levels, with linear paths at zero/sign changes. Prepare again to
upgrade version 1. Standalone command paths need editing after relocation.

[Custom display files](../FRELLED%206/docs/guides/ANIMATION_DISPLAY_FILES.md) add readable
text/JSON inputs with all frames required. Missing values retain prepared curves.
Templates are `FRELLED 6/examples/animate_display.py` and `animate_display_endpoints.py`.
[Endpoint parameters](../FRELLED%206/docs/ANIMATION_ENDPOINT_PARAMETERS.md) lists
controls/precedence. `SETUP_ANIMATION = None` creates WholeCube/camera from FITS.
Changed startup settings/source identity require a new name.
[Previous handoff](CURRENT_ARCHIVE_2026-10-23_STAGE16.md) retains detail.

## Stage 15 advanced cameras and animation

[Camera controls and turntables](../FRELLED%206/docs/FIGURES_STAGE15.md) covers
camera controls, recording and encoding.
Region cameras retain both FOVs. PNG/JPEG and cancellable MP4 restore state.
Padded clipping includes labels. Unlimited sampling becomes 16 for animation.
Long recordings remain unbenchmarked.

## Stage 14 figures and region clipping

[Figure cameras/export](../FRELLED%206/docs/FIGURES_STAGE14.md) covers cameras,
capture, preview and legend typography.
Region cameras retain framing and output settings. Auto includes axes/bars.
PNG/JPEG/raster EPS use antialiased capture. Clip FITS and Hide others default on.
Capture restores the view. Saves exclude transient masks. Typography details remain
in the report.

Display controls has Show FITS and [Region clip](../FRELLED%206/docs/REGION_CLIP.md).
Region clip defaults off and requires one selected active region. Camera clipping
takes precedence. Split views cannot clip independently. Rhys will update help.

## Accepted figure foundations

[Stage 13](../FRELLED%206/docs/FIGURES_STAGE13.md) manages component visibility.
[Stage 12](../FRELLED%206/docs/FIGURES_STAGE12.md) provides eight annotation types.
Scale 1.0 is the header beam size. Both help pages remain placeholders.
[Stage 11](../FRELLED%206/docs/FIGURES_STAGE11.md), `figures.py`, provides
Screen/Print/Custom colours and packed fonts. Region axes have independent colours.
Grid and Selectable default off. Region mapping Select temporarily unlocks axes.

## Project storage

Projects own immutable `Assets/` exports. Compatible exports copy between projects.
The disposable index owns no images. Local assets remain discoverable without it.
`viewer/work_paths.py` defaults jobs/index/automatic projects to
`../User Stuff/Testing/`, overridden with `FRELLED_WORK_DIR`. Retain wanted projects
elsewhere and close workers before clearing Testing. Scripted saves must use
`viewer.saving.save_project`. Save As copies managed outputs/assets and preserves
the original. Relative references support relocation. Launchers retain trusted
startup and the session 2.7 keymap. FITS/installation dependencies remain external.
Historical checks need path adaptation. Retained evidence is in Git.

## Accepted viewing and UI behaviour

Earlier stages and [Phase 2 UX refinements](../FRELLED%206/docs/PHASE2_UX_REFINEMENTS.md)
remain accepted. The template starts in Full data. New isosurfaces default to Transparent.

## Help, project folders and analysis

Help reviews remain accepted ([evidence](EVIDENCE_INDEX.md)). Move the bounding-box
sentence from Mask FITS to Make FITS. Native help keeps boxed `##`, unboxed `###`
and default-closed `####`. Unfinished sections retain PLACEHOLDER text.

Phase 3 [project folders](../FRELLED%206/docs/PROJECT_FOLDER.md) retain analysis in
`Regions/` and `Mbspect/`. First-write analysis resumes after folder selection.
Folder changes adopt assets. Save As copies managed products.

[Sum flux](../FRELLED%206/docs/SUM_FLUX.md) supports Cubes, Arbitrary geometry and
editable voxel clouds, with automatic results and export. Limits remain in the report.

[Header editing](../FRELLED%206/docs/FITS_HEADER_STAGE10C.md) retains isolated drafts
and atomic saves. Structural/scaling edits require confirmation. Coordinates need
Redraw and products need regeneration. [Histories](../FRELLED%206/docs/REGION_HISTORY_STAGE10C.md)
retain settings, timestamps and accepted headers through region renaming/deletion.

## Checks and remaining limitations

Accepted Stage 14–16 checks remain in their feature reports. They cover
integration/GPU regressions, interpolation, native Prepare/Run/Cancel, package
copying, custom display files and FITS-only startup. Configurations were isolated
and selected panels/outputs inspected. The final Stage 16 guide/template review
checked descriptions, Python syntax and executable comparisons. Projection
orbiting is user-confirmed. No numerical orbit speedup is claimed. Broad
science/performance/provider suites were not rerun.

Coordinates/Navigation use the right TOOLS region (N), other panels the left UI
region (T). Navigation Auto starts off and slice locking takes precedence. First
axes redraw after changing Analysis FITS preserves XY. Selection outlines remain
enabled.
Scientific operations remain synchronous after busy controls paint. Split views
cannot clip independently. The 15-field region format remains. Baseline masks do
not exclude FITS voxels. Pre-Hanning records earlier smoothing without resampling.
Existing WCS/beam/library and position-fit uncertainty limits remain documented.
Regional Sum flux Alt+B still lacks separate GUI verification. Project copying
uses ordinary files and can duplicate storage. Arbitrary user-added Blender
resources are not automatically gathered. Completed-source installations and
FITS inputs are not bundled into saved projects.
