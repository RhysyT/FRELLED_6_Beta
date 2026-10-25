# Current handoff — 2026-10-25

## Current scope and next action

Phase 3 is accepted and backed up as `phase-3-complete`. Development remains on
`phase3-project-assets`; `main` retains Phase 2. See [LOCAL_GIT.md](LOCAL_GIT.md).
Stage 18 and all demos have Rhys's acceptance. Rhys authorised Stage 19 particle
GUI implementation only. The [first GUI pass](phase4-particles/stage19/README.md)
is ready for his review and refinement. Vector GUI and rendering have not begun.
The [preceding handoff](PHASE4_STAGE19_HANDOFF.md) retains experiment links and
Stage 18 decisions. Maintained viewer Python now includes the particle scaffold.
The template and launchers remain unchanged. Cache UI is unimplemented.
[Pre-investigation handoff](CURRENT_ARCHIVE_2026-10-24_PHASE3.md).

## Stage 19 particle GUI

`viewer/particles.py` adds the expanded "Particle display" panel immediately below
"Main data controls" in "FITS Display". Plus/minus, editable names, independent
visibility intent, N-body/SPH, GPU rectangles/Native, colour, size, base opacity,
column menus and single-file/sequence controls are present. Choosing a source
records a path only. Draft components expose controls for GUI review, with an
explicit no-particles-loaded notice. There is no reader, metadata/sequence scan
or renderer. Help and unfinished-function tooltips remain placeholders.

Positive ordered manual start/end values already set playback/preview bounds and
frame the visible timeline from zero with 10% padding. Zero/invalid bounds leave
it alone. Sequence bounds are disabled placeholders, separate from manual values.
Column menus are prepared for headers, defaulting size to column four where
available and colour to Custom. The report records Rhys's file/animation contract.
21 focused Blender checks passed, including save/reopen and lifecycle, plus six
GUI check groups with inspected screenshots. The final native review passed after
correcting a test-harness startup warning/crash. No performance tests were repeated.

## Phase 4 isolated particle investigation

[Initial study](phase4-particles/README.md),
[switching/mixed follow-up](phase4-particles/round2/README.md) and
[vectors](phase4-particles/vectors/README.md) retain timings, demos and checks.
Rhys accepts one million logical particles as the internal testing ceiling.
GPU rectangles are preferred, with native available for FITS coexistence.
Do not continuously update inactive alternatives. Native ghosting remains
unisolated. GPU vectors are selected, with GUI organisation pending.
Responsive SPH takes priority over transparent-FITS interleaving, which remains
limited. Halos are visual kernels, not normalised density. Actual FITS integration,
real SPH data, opacity, other GPUs, long playback and export remain untested.
Stages 20–23 may use synthetic inputs. Stage 24 uses real files. Stage 25 is
cleanup/backup. Count controls remain Phase 5 work.

## Phase 3 finish and Figures help

[Final checks](phase3-final/README.md) cover projection-aware "Side labels" after
region-axes Redraw in XY/XZ/ZY and the prepared-animation placeholder. All six
Figures help files are accepted. 87 focused checks and six native GUI checks
passed, including save/reopen and help parsing. No broad suites or new
figure/animation exports were run for those changes.

## Accepted axis refinements

[Stage 17](stage17-refinements/README.md) covers selected-region Redraw, label
rotation and plot/help refinements (34 checks, four GUI groups).
[Physical axes](physical-region-axes/README.md) adds manual distances or positive
D = cz/H0, with H0 71. Spectral axes retain Analysis coordinates. No cosmological
or peculiar-velocity correction is applied.
[Cached spherical rotation](physical-region-axes/refinements/README.md) reduced
generation time, with 62 numerical/lifecycle checks and nine GUI checks.

## Stage 16 display animation

[Display animation and scripting](../FRELLED%206/docs/FIGURES_STAGE16.md) uses
`viewer/display_animation.py`, its setup/frame/worker modules and `frelled_animation/`.
Packages rebase with saves. Changes require preparation again. Opening never renders.
Windows and graphics are required. Upgrade version 1 by preparing again.
[Custom display files](../FRELLED%206/docs/guides/ANIMATION_DISPLAY_FILES.md) and
[endpoint parameters](../FRELLED%206/docs/ANIMATION_ENDPOINT_PARAMETERS.md) document
external scripts and FITS-only setup. [Previous handoff](CURRENT_ARCHIVE_2026-10-23_STAGE16.md)
retains version-2 interpolation and relocation details.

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

Projects own immutable `Assets/` exports. The disposable index owns no images.
`viewer/work_paths.py` defaults to `../User Stuff/Testing/`, overridden with
`FRELLED_WORK_DIR`. Close workers before clearing Testing and retain wanted projects
elsewhere. Scripted saves use `viewer.saving.save_project`. Save As copies managed
assets and preserves the original. Relative paths support relocation.
FITS/installation dependencies remain external. Historical checks need path adaptation.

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

Accepted Stage 14–17 checks remain in their feature reports. They cover GPU
regressions, animation workflows, custom scripting, physical coordinates and
UI refinements. Configurations were isolated and selected outputs inspected.
Broad science/performance/provider suites were not rerun at completion.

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
