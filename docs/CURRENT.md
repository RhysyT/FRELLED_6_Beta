# Current handoff — 2026-10-25

## Current scope and next action

Phase 3 is accepted and backed up as `phase-3-complete`. Development remains on
`phase3-project-assets`; `main` retains Phase 2. See [LOCAL_GIT.md](LOCAL_GIT.md).
Stages 18 and 19 are accepted. [Stage 20 N-body loading and animation](phase4-particles/stage20/README.md)
has accepted core functionality. The [refinement pass](phase4-particles/stage20/refinements/README.md)
adds compact controls, shared colour schemes and size multipliers, ready for
Rhys's review. The [Single-mode follow-up](phase4-particles/stage20/single-ux/README.md)
adds metadata reset and static frame inference. It retains GPU/native display.
SPH and vector loading
remain placeholders. Next is Stage 21 SPH when requested.
The maintained template/launchers are unchanged. Cache UI is unimplemented.
[Pre-investigation handoff](CURRENT_ARCHIVE_2026-10-24_PHASE3.md).

## Stage 20 N-body implementation and accepted GUI

`viewer/particles.py` retains "Particle display" below "Main data controls".
`particle_io.py`, `particle_runtime.py` and `particle_render.py` implement numeric
text/FITS tables, component ownership, frame callbacks and GPU/native rendering.
Source selection/path edits load N-bodies. Refresh rereads the source. Appearance,
visibility and columns are wired. Only the selected renderer exists.

Single-file metadata/explicit row counts index from the first stored frame.
Sequences discover bounds, warn/hold preceding frames across gaps, and retain one
table. Malformed/non-finite data produce errors. Size is radius in input pixels
(column four by default). Column sizes have a multiplier, reset to 1 when chosen,
separate from custom radius. Colour columns use their current-frame range and
the same 27 schemes as Display controls. Source/range edits set the timeline.
Reopening/undo preserves saved time. Compact animation keeps fixed counts for
Single and allows variable counts for Sequence. The component tooltip has the
requested wording, followed by Blender's hardcoded "Select List Item" hint.
Selecting Single resets Particles to zero for metadata detection. Later manual
edits remain available. One stored frame sets both bounds from `_NNN` or to 1
without a suffix. Frame 0 is supported. Panel tooltips have terminal full stops.
Sources remain external, without asset copying or storage changes.

Pixels follow `spectral.world`: `(x,y,z)` becomes `(x,z*stretch,y)`. Particle-only
stretch defaults to 1. "Advanced display controls" enables stretch for particles.
Radii stay round. All 81 core/appearance checks passed again, plus 24 Single UX
checks and five GUI views. Earlier GUI/trusted startup evidence remains linked.
Screenshots were inspected. No FITS coexistence or benchmark was run. Full help
remains Rhys's placeholder.

The supplied test sequence has 10,000 persistent particles across 100 frames,
within M33's 300×270×80 pixel dimensions. Files and a ready-to-open demo are in
`%TEMP%/FRELLED-stage20/Stage20 N-body/`. The reproducible generator is
`tools/make_stage20_nbody_sequence.py`. See the Stage 20 report for format,
reader policies, evidence and remaining limits.

[Stage 19 vectors](phase4-particles/stage19-vectors/README.md) remain GUI only,
with disabled actions. Later readers must restrict each region's vectors to it.

## Phase 4 isolated particle investigation

[Initial study](phase4-particles/README.md),
[switching/mixed follow-up](phase4-particles/round2/README.md) and
[vectors](phase4-particles/vectors/README.md) retain timings, demos and checks.
The testing ceiling is one million logical particles. GPU rectangles are preferred,
with native for FITS coexistence. Do not update inactive alternatives. Native
ghosting remains unisolated. GPU vectors are selected. Responsive SPH takes
priority over transparent-FITS interleaving. Halos are visual kernels, not
normalised density. FITS integration, real SPH data, other GPUs, long playback
and export remain untested.
Stages 20–23 may use synthetic inputs. Stage 24 uses real files. Stage 25 is
cleanup/backup. Count controls remain Phase 5 work.

## Phase 3 finish and Figures help

[Final checks](phase3-final/README.md): projection-aware "Side labels", prepared
animation placeholder and accepted Figures help. 87 focused/six GUI checks passed.

## Accepted axis refinements

[Stage 17](stage17-refinements/README.md) covers Redraw and label refinements.
[Physical axes](physical-region-axes/README.md) uses manual distances or positive
D = cz/H0 (H0 71), without cosmological/peculiar-velocity correction. Spectral axes
retain Analysis coordinates. [Cached rotation](physical-region-axes/refinements/README.md)
passed 62 numerical/lifecycle checks and nine GUI checks.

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

[Camera controls/recording](../FRELLED%206/docs/FIGURES_STAGE15.md) retain both
FOVs, restore state and pad clipping for labels. Unlimited sampling becomes 16
for animation. Long recordings remain unbenchmarked.

## Stage 14 figures and region clipping

[Figure cameras/export](../FRELLED%206/docs/FIGURES_STAGE14.md) retain framing and
output settings. Auto includes axes/bars. PNG/JPEG/raster EPS use antialiased
capture. Clip FITS/Hide others default on. Saves exclude transient masks.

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

[Header edits](../FRELLED%206/docs/FITS_HEADER_STAGE10C.md) use isolated drafts and
atomic saves. Structural/scaling edits require confirmation. Coordinates need
Redraw and products regeneration. [Histories](../FRELLED%206/docs/REGION_HISTORY_STAGE10C.md)
retain settings/headers through region renaming/deletion.

## Checks and remaining limitations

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
