# Current handoff — 2026-10-21

## Current scope and next action

Phase 2 and Phase 3 [project-owned assets](../FRELLED%206/docs/PHASE3_PROJECT_ASSETS.md)
are accepted. Work remains local on `phase3-project-assets`, with no Phase 3 push.
`phase3-project-assets-v1` retains the storage baseline. Main/`phase-2-complete`
are backed up to [GitHub](https://github.com/RhysyT/FRELLED--6). Stages 11-14 and
Region clip, including live transform updates, are accepted.
Stage 15 advanced cameras/turntables is accepted. Stage 16 display animation is
implemented locally with bounded integration/GPU, cancellation and storage checks.
Rhys confirms data-display/isosurface animation and endpoint-order handling.
The first camera/UI/performance refinements are checked locally. Next is Rhys's
continued review, including FITS sequences, maps and the refined behaviour. Cache-management UI remains
unimplemented. Do not begin another roadmap stage without an assignment.

## Stage 16 display animation

[Display animation and scripting](../FRELLED%206/docs/FIGURES_STAGE16.md) uses
`viewer/display_animation.py`, `animation_setup.py`, `animation_frames.py`,
`display_animation_worker.py` and the standard-library-only `frelled_animation/`
package. FITS Figures has **Animate ALL THE THINGS!**, start/end snapshots,
Prepare, Run, a prepared-package selector, progress and Cancel. Frame assigns
animation time. The displayed 2D slice is recorded independently.

Prepared scene/JSON packages under project `Animations/` share assets. Endpoint/
option changes require preparation again. Run uses the current camera path, with
MP4 becoming PNG. Cancel retains completed frames. Initial PNGs are reused when
sufficient. Temporary exports are removed between frames. Saves copy/rebase
packages. Opening never starts rendering. Endpoint drafts save normally.

Display/export bounds, stretch, heightfield scale, background, camera and one
region/map family interpolate. Other settings use end values. Scientific changes
regenerate maps. Empty levels remove stale geometry. FITS sequences require
matching grids/calibration/sampling. Linked Analysis follows sequences, retaining
header overlays. The template is `FRELLED 6/examples/animate_display.py`. Windows
and a graphics-capable Blender session are required.

The Figures preview caches metadata instead of validating every frame on redraw
(about 0.8 s per validation in Rhys's M33 file). WholeCube Auto includes visible
main axes. Captures retain its selection-suppressed bounding box. Advanced controls
and render/path operators fall back to the last region camera, retained on save.
Frames/s defaults to 25. Both animation paths print file/total time per frame.
Worker timings reach the original console. Show FITS does not release cached GPU
textures. Standalone rendering can run with the preparation viewer closed.

## Stage 15 advanced cameras and animation

[Camera controls and turntables](../FRELLED%206/docs/FIGURES_STAGE15.md) uses
`camera_animation.py`, `animation_recording.py` and `animation_encode.py`.
Region cameras retain both FOVs. N Frames/turn gives a turn from 1 to N+1.
The padded Timeline holds final slices. Start/End are inclusive. PNG/JPEG and
cancellable MP4 restore state. Padded clipping includes labels. Unlimited
sampling becomes 16 for animation. Long recordings remain unbenchmarked.

## Stage 14 figures and region clipping

[Figure cameras/export](../FRELLED%206/docs/FIGURES_STAGE14.md) uses
`figure_export.py`, `figure_capture.py`, `figure_preview.py` and `legend_typography.py`.
Region cameras retain FOV/dimensions/format. Auto includes visible axes/bars,
excluding annotations. Title size/gap affect axes and bars. Mapping > Axes >
Text size works without region axes. PNG/JPEG/raster EPS use antialiased capture.
Clip FITS and Hide others default on. The former clips camera views/exports.
The latter is export-only. Capture restores the view. Saves exclude transient masks.

Display controls has Show FITS and [Region clip](../FRELLED%206/docs/REGION_CLIP.md).
Region clip defaults off, requires one selected active region and saves with the
project. Camera clipping takes precedence. Visited projection masks remain cached.
Transforms update a tiny float image without recompiling graphs. Shared materials
prevent independent split-view clipping. Rhys will update help.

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

Display and Analysis help reviews remain accepted, with reports in
[EVIDENCE_INDEX.md](EVIDENCE_INDEX.md). One correction remains: move the
bounding-box sentence from Mask FITS to Make FITS. Native help keeps boxed `##`,
unboxed `###` and default-closed `####` headings. Unfinished sections retain
PLACEHOLDER text. Detailed opacity combinations remain deferred to phase 6.

Phase 3 extends [project-folder behaviour](../FRELLED%206/docs/PROJECT_FOLDER.md).
First-write analysis resumes after folder selection and cancels when dismissed.
`Regions/` and `Mbspect/` retain analysis products. Folder changes adopt assets
and route outputs. Save As copies managed products.

[Sum flux](../FRELLED%206/docs/SUM_FLUX.md) supports Cubes, Arbitrary geometry and
editable voxel clouds, with automatic results and export. Limits remain in the report.

[Header editing](../FRELLED%206/docs/FITS_HEADER_STAGE10C.md) retains isolated drafts
and atomic saves. Structural/scaling edits require confirmation. Coordinates need
Redraw and products need regeneration. [Histories](../FRELLED%206/docs/REGION_HISTORY_STAGE10C.md)
retain settings, timestamps and accepted headers through region renaming/deletion.

## Checks and remaining limitations

Stage 16 checks cover all map families, multiple volumes, camera/slice interpolation,
Analysis/headers, transient exports, copying/movement, worker failure and cancellation.
The 21 October M33 review passed 18 refinement assertions, including Auto-FOV,
capture restoration, unselected rendering, preview caching and camera fallback
after reopen. Stage 14/15 integration/GPU regressions passed 18/21 and 30/17 again.
Configurations were isolated and selected captures/panels inspected. Detailed
evidence and limitations remain in the feature reports. Projection orbiting is
user-confirmed. No numerical orbit speedup is claimed. Broad science/performance/
provider suites were not rerun.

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
