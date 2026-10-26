# Current handoff — 2026-10-26

## Current scope and next action

The [regression suite](REGRESSION_SUITE.md) passed 118 entries and an eight-entry
GUI-launcher recheck. It maintains 82 baseline scripts. All 293 baseline scripts
and 375 current tools have recorded dispositions.
[Validation/exclusions](regression-suite/README.md) distinguish maintained
coverage from remaining gaps. The inventory audit prevents silent omissions.
Use the runner for migrated checks.

Phase 3 is accepted and backed up as `phase-3-complete`. Development remains on
`phase3-project-assets`; `main` retains Phase 2. See [LOCAL_GIT.md](LOCAL_GIT.md).
Stages 18–21 are complete per Rhys. [Stage 21 fuzzy particles](phase4-particles/stage21/README.md)
provides diffuse GPU halos sharing Stage 20's readers and appearance controls.
Next is Rhys's review of the coverage/exclusions, then Stage 22 vectors when requested. Vector loading remains
a placeholder. No later stage is authorised by this handoff.
The maintained template/launchers are unchanged. Cache UI is unimplemented.
[Pre-investigation handoff](CURRENT_ARCHIVE_2026-10-24_PHASE3.md).

## Particle implementation and accepted GUI

`viewer/particles.py` retains "Particle display" below "Main data controls".
`particle_io.py`, `particle_runtime.py` and `particle_render.py` implement numeric
text/FITS tables, component ownership, frame callbacks and GPU/native rendering.
N-body/SPH loading, appearance, visibility and animation are wired. SPH is GPU-only,
preserving the N-body method. Switching retains the source; GPU styles share one
renderer/shader and refresh textures once. Native builds on demand.

The accepted [Stage 20 controls/readers](phase4-particles/stage20/README.md) handle
text/FITS tables, constant-count Single and variable-count Sequence. Gaps warn/hold
preceding frames. Bad rows are rejected. Single resets Particles for metadata,
allowing overrides. Static frames use `_NNN` or 1, including frame 0. Colour schemes
use current-frame ranges. Size defaults to column four with a multiplier reset
to 1 on selection, separate from custom radius. Reopen/undo preserves saved time.
Blender appends "Select List Item" after the requested tooltip.

Pixels map to `(x,z*stretch,y)`, stretch 1 without FITS. Radii stay round. SPH size
is outer support radius, without guessed h/2h conversion. Smoothstep fades from
Base opacity to zero at the edge. Additive overlaps brighten without sorting.
Sharp GPU components draw first for depth. These are visual kernels, not density
maps. Transparent-FITS interleaving remains limited.

The feature report retains numerical fade, overlap, depth, playback, mixed-mode,
undo/reopen and viewport evidence. Sources remain external. No FITS integration
or benchmark was added. Full particle help remains a placeholder.

`tools/make_stage20_nbody_sequence.py` regenerates the 10,000-particle/100-frame
M33 sequence inside Testing. Earlier demos remain in the Stage 20/21 reports.

[Stage 19 vectors](phase4-particles/stage19-vectors/README.md) remain GUI only,
with disabled actions. Later readers must restrict each region's vectors to it.

## Phase 4 isolated particle investigation

[Initial study](phase4-particles/README.md),
[switching/mixed follow-up](phase4-particles/round2/README.md) and
[vectors](phase4-particles/vectors/README.md) retain timings, demos and checks.
The ceiling is one million logical particles. GPU rectangles are preferred, with
native for FITS coexistence. Do not update inactive alternatives. Native ghosting
remains unisolated. GPU vectors are selected. Halos are visual kernels, not
normalised density. FITS integration, real SPH, other GPUs and long playback
remain untested. Responsive SPH takes priority over transparent-FITS interleaving.
Subsequent stage scope remains in the feature report. Count controls await Phase 5.

## Phase 3 finish and Figures help

[Final checks](phase3-final/README.md) retain accepted side labels, animation
placeholder and Figures help.

## Accepted axis refinements

[Stage 17](stage17-refinements/README.md) covers Redraw/labels.
[Physical axes](physical-region-axes/README.md) use manual distances or positive
D = cz/H0 (H0 71), without cosmological/peculiar-velocity correction. Spectral axes
retain Analysis coordinates. [Cached rotation evidence](physical-region-axes/refinements/README.md).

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

[Camera controls](../FRELLED%206/docs/FIGURES_STAGE15.md) retain both FOVs and
state restoration. Unlimited animation sampling becomes 16. Long recordings
remain unbenchmarked.

## Stage 14 figures and region clipping

[Figure cameras/export](../FRELLED%206/docs/FIGURES_STAGE14.md) retain framing and
output settings. Auto includes axes/bars. PNG/JPEG/raster EPS use antialiased
capture. Clip FITS/Hide others default on. Saves exclude transient masks.

Display controls has Show FITS and [Region clip](../FRELLED%206/docs/REGION_CLIP.md).
Region clip defaults off and requires one selected active region. Camera clipping
takes precedence. Split views cannot clip independently. Rhys will update help.

## Accepted figure foundations

[Stage 13](../FRELLED%206/docs/FIGURES_STAGE13.md) manages visibility.
[Stage 12](../FRELLED%206/docs/FIGURES_STAGE12.md) provides eight annotations
(beam scale 1.0 uses the header). Both help pages remain placeholders.
[Stage 11](../FRELLED%206/docs/FIGURES_STAGE11.md) provides display colours and
packed fonts. Region axes have independent colours.
Grid and Selectable default off. Region mapping Select temporarily unlocks axes.

## Project storage

Projects own immutable `Assets/` exports. The disposable index owns no images.
`viewer/work_paths.py` defaults to `../User Stuff/Testing/`, overridden with
`FRELLED_WORK_DIR`. Close workers before clearing Testing and retain wanted projects
elsewhere. Scripted saves use `viewer.saving.save_project`. Save As copies managed
assets and preserves the original. Relative paths support relocation.
FITS/installation dependencies remain external. Unmaintained historical checks
still need individual path adaptation. The sole production fix in this testing
task shortens Mbspect publication's temporary hard-link name, avoiding a confirmed
Windows path-length failure. It does not provide arbitrary long-path support.

## Help, project folders and analysis

Help reviews remain accepted ([evidence](EVIDENCE_INDEX.md)). Move the bounding-box
sentence from Mask FITS to Make FITS. Native headings and unfinished PLACEHOLDER
sections retain their accepted behaviour.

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
