# Stage 21 — fuzzy particles in the real-time viewer

25 October 2026. Rhys declared Stage 20 complete and requested the existing SPH
controls be connected to the accepted GPU particle renderer. Stage 21 is ready
for practical review. Vectors remain Stage 22 work. No maintained template,
launcher, storage implementation or scientific input was changed.

## Display and controls

Choose **SPH** in "Particle display" and load the same text/FITS table formats as
N-bodies, or switch an already loaded component to SPH. The file browser, path
edits, refresh, visibility, removal, custom/property colours, all 27 colour schemes,
custom/column sizes, multipliers and "Base opacity" now work for fuzzy particles.
Single-file metadata/overrides, automatic static-frame numbering and numbered
sequences use the accepted Stage 20 readers. Sequence particle counts may vary.

SPH always uses GPU rectangles. The disabled method selector shows GPU, while
the N-body GPU/Native choice is retained for a later switch back. A loaded mode
switch keeps its current source instead of rereading the file. Sharp/soft GPU
modes reuse the renderer and shader; changing style currently refreshes its data
textures once. Native objects are built or removed on demand. No inactive
alternative is continually updated.

The displayed **outer support radius R** is "Size" in input pixels, or the chosen
size column multiplied by "Size". Zero radii remain allowed and negative radii
are rejected. No automatic h-to-2h conversion is guessed. If a file's smoothing
length requires support 2h, its display multiplier can be set to 2. Spectral
stretch applies to particle centres using `(x,y,z) -> (x,z*stretch,y)` and leaves
the displayed halo round, as for Stage 20 radii.

## Radial profile and drawing

This is the Stage 18 smooth visual profile. At projected distance r from the
centre, let u = r/R. For 0 ≤ u ≤ 1,

`a = Base opacity × (1 − 3u² + 2u³)`.

Beyond R the contribution is zero. The fragment outputs `(colour × a, a)` and
uses additive premultiplied blending. Halos therefore overlap without requiring
particle-depth sorting. "Base opacity" scales the peak contribution. Larger
radii illuminate more area, and overlaps can saturate. Colours add rather than
forming a weighted average of a physical property.

The same texture-backed instanced rectangle shader draws N-bodies with the old
sharp branch. Fuzzy particles test existing opaque depth but never write depth
against one another. Sharp GPU components are drawn before fuzzy components,
independent of component-list order, so their opaque depth is available first.
GPU depth/blend state is restored after every draw.

These are visual kernels, not a mass/density-normalised SPH reconstruction.
Actual FITS-transparent-slice interleaving remains limited, as in Stage 18.
FITS integration, figure/region clipping, camera export and recording integration,
real simulation formats, long playback and other graphics backends remain later
checks. No settled performance benchmark was rerun.

## Code and lifecycle

- [particles.py](../../../FRELLED%206/viewer/particles.py) removes SPH placeholders,
  connects reader/range callbacks and preserves the accepted compact layout.
- [particle_runtime.py](../../../FRELLED%206/viewer/particle_runtime.py) shares sources,
  settings, frame updates and lifecycle across modes, forces GPU for SPH and
  restores loaded SPH components on load/undo/redo. Obsolete saved SPH placeholder
  status text is cleared without automatically loading sources marked unloaded.
- [particle_render.py](../../../FRELLED%206/viewer/particle_render.py) adds the soft
  fragment branch, additive blending and depth handling to `QuadRenderer`.

Save/reopen uses `saving.save_project` and the ordinary trusted startup. Sources
remain external. Hidden components release their renderer while retaining loaded
intent. Missing/invalid data report errors and clear stale display buffers.
Help remains a placeholder for Rhys to write.

## Validation and practical demo

Blender 5.2.1, RTX 2060/OpenGL, isolated existing Stage 20 config and preference
autosaving disabled. Disposable products use `viewer/work_paths.py` with
`FRELLED_WORK_DIR=%TEMP%/FRELLED-stage20`, under `Stage21 SPH/`.

- [34 focused SPH checks](checks.json), via
  [check_stage21_sph.py](../../../tools/check_stage21_sph.py): text/FITS loading,
  variable-count sequences, coordinates/stretch, colours, radii/multipliers,
  opacity, source/renderer reuse, native switching, visibility, Single metadata,
  manual overrides, save/reopen, independent components, errors and cleanup.
- [105 Stage 20 regression checks](regressions.json) passed again. The former
  SPH-placeholder assertions in the maintained core/GUI checks were updated to
  expect functional fuzzy drawing. Historical Stage 19 checks were not rewritten.
- [20 real-viewport checks](gui-checks.json), via
  [review_stage21_sph.py](../../../tools/review_stage21_sph.py): shader compilation,
  numerical radial fade, opacity scaling/zero, additive overlap, opaque GPU and
  Blender-geometry depth, mixed native/GPU drawing, frame 100, timeline playback,
  actual undo/redo, demo saving and restored GPU state. Ten views were captured.
  Relevant views were visually inspected.
- [Normal trusted demo reopen](reopen-check.json) restores 10,000 fuzzy particles,
  frame 1 within range 1–100, compiled GPU resources and the hidden comparison.

The linear readback at u = 0, .25, .5, .75, .9 and 1.1 was
`.2502, .2086, .1248, .03955, .00716, 0` for base opacity .25. Halving opacity
gave `.1248` at the centre and two coincident halos gave `.5029`.
Initial harness assumptions were corrected: display-sRGB readback needed decoding
to linear RGB, and Eevee's opaque colour is composited separately from the
POST_VIEW halo buffer. No production change was required for those test issues.
The final numerical checks and green-occluder screenshot agree.

Selected evidence: [radial fade](radial-profile.png),
[opaque geometry](opaque-geometry-depth.png), [10,000 fuzzy particles](sph-frame001.png),
[column colours](sph-frame100-colour.png), [mixed components](mixed-components.png),
[reopened demo](demo-reopened.png). Logs: [focused](check.log), [core](core.log),
[appearance](appearance.log), [Single](single.log), [GUI](gui.log), [reopen](reopen.log).

For practical testing, open
`%TEMP%/FRELLED-stage20/Stage21 SPH/Demo/Open_Fuzzy halo.cmd` and press Space.
It reuses the unchanged 10,000-particle, 100-frame M33-sized sequence. The saved
SPH component uses radius multiplier 8 and base opacity .02 to make its diffuse
appearance easy to inspect. "N-body comparison" is loaded but hidden and can be
toggled independently. These are demo settings, not new component defaults.
