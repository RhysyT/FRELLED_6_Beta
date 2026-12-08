# Current handoff — Stage 40 editing review deferred, 8 December 2026

## Scope and next action

Rhys accepts the Direct GPU offscreen export route after testing standard 3D
stills, 3D turntables, 2D heightfields and maps with annotations. He also confirms
the preceding four refinements: sensible Altitude dragging, project selection
from the movie browser, the selected live animation shader and blackground.
[First refinement batch](intensity-shading/STAGE40_REFINEMENTS.md).

**Accepted:** region maps now follow their parent's automatic 2D slice visibility.
Rhys also reports that Normalised min/max dragging is much improved. The drag
step has now been halved again as requested and is ready for review.

**Next conversation:** FITS object editing with different intensity shaders has
inconsistencies which Rhys will describe in more detail. Editing is not accepted
as complete. His manual findings supersede any broader impression given by the
earlier automated checks. Investigation is deferred to that conversation. This
does not close Stage 40 or authorise another roadmap stage.
[Implementation and evidence](intensity-shading/STAGE40_SELECTION_AND_MAPS.md).

## Map controls and visibility

`mapping.py` supplies separate Normalised minimum/maximum UI aliases with a 0–1
soft range and a further-halved drag step (0.5). Image maps, contours and surfaces
share their original saved values. Actual mode and scientific generation validation retain
their existing behaviour. No new help entry was written.

`regions.update_visibility` records the existing frame-dependent region result
separately from manual figure hiding. `component_visibility.py` gates region-owned
maps using that result, resolving ownership from objects or their collections.
This covers axes, colour bars and other generated maps. Existing slice geometry,
sparse-index rules, master controls and ordinary annotation policy remain.
Legend visibility and main-axis replacement also follow the gate. Legend/axis
updates occur synchronously when the parent slice result changes, including in
animation workers which do not wait for an interactive timer.

## FITS selection and edit mode

**Provisional implementation:** Rhys reports inconsistencies across intensity
shaders. No detailed reproduction has been supplied yet. The following describes
the existing implementation, not accepted editing behaviour.

The selection fault was native Bounds drawing, which prevented normal interior
mouse picking despite an enabled selection control. `native_fits.py` now supplies
a reversible transparent native shader output for selectable or edited FITS
meshes, retaining ordinary mesh picking, vertices and selection outlines. Locked
meshes keep the preceding cheaper Bounds route. `direct_gpu.py` reconciles this
with the actual selection lock. Eevee, captures, saves and unregistering restore
native appearance. Existing failure-dialog choices are retained.

The screenshot's UV error was reproduced: Blender's ordinary mesh UV collection
is empty during BMesh editing. An evaluated copy exposed UVs but failed the live
coordinate check. `slice_mesh.py` therefore snapshots the live BMesh into plain
Python records, without Blender mesh allocations. Standard, velocity and
reduction readers use this route while editing. Geometry stamps detect live
changes. Automatic viewport updates keep the edited stack active while orbiting
and resume projection selection after object mode returns. The renderer still
requires its original quad-slice geometry contract.

## Export and accepted renderer behaviour

Figures and animations retain the offscreen implementation, all six intensity
methods and velocity colours, usual cameras, clipping, axes, annotations and
backgrounds. Direct GPU FITS output supports up to 4096 pixels per side, with
3840 × 2160 checked. Scene-linear colour is saved through Blender's colour
management once. Native Eevee exports and existing PNG/JPEG/EPS and movie encoding
paths remain. [Export report](intensity-shading/GPU_EXPORT.md).

Camera recording keeps the selected GPU preview between frame captures. The
shared offscreen helper pauses the draw handler during explicit capture, then
restores existing GPU suppression before redraw. Blackground depth includes
visible generated map bounds while retaining the parent's projected silhouette.
Altitude's stored degree range is repaired for new and existing cameras. The
movie-path operator uses the existing project-folder gate and resumes after
project declaration, saving and any existing image-placement decision.

Direct GPU remains the new-viewer default. Standard accumulation remains its
default intensity method. The velocity checkbox silently selects Standard,
remembers the preceding method per volume/mode and restores it when disabled.
Choosing another method asks whether to disable velocity. Velocity remains
unavailable with several loaded volumes. [Velocity](intensity-shading/VELOCITY_GPU.md).

2D uses Eevee and restores the remembered renderer on returning to 3D. GPU requires
Blink mode and one visible volume. Eevee Blink is optional. Multi component,
half precision, simplified shading and VR retain their established choices and
renderer returns. The first-ready-draw interface lock remains.
[Defaults and returns](intensity-shading/GPU_DEFAULT_AND_RETURNS.md),
[modes and Blink](intensity-shading/MODE_RENDERERS_AND_BLINK.md).

## Validation and practical limits

The 8 December slider-only run passes **9 checks**, including a native 24-pixel
drag changing each endpoint by approximately 0.08, half the previous 0.16. Only
the slider adjustment was checked in this follow-up. Object editing was deferred.

The preceding batch passed **93 focused checks**, including native mouse dragging,
FITS picking across mode changes/map generation/save-reopen, all six methods and
velocity in edit mode, live vertex changes, and XY/XZ/ZY map visibility. Colour
bars restore immediately on frame changes. Related regressions passed **60 export,
75 velocity, 19 GPU-failure confirmation and 43 renderer/multi-volume mode checks**
(290 total at that checkpoint). Rhys's later editing findings remain unresolved.
Screenshots of the controls, edit display and inside/outside
slice states were inspected. The preceding four-refinement suite passed 21 at its
own checkpoint and was not repeated here.

Runs use numbered disposable folders below `../Beta Release Testing/P64/` and
`P62/`, with isolated Blender resources, management settings and an image
repository. The retained P55 blend is not overwritten and its hash is checked.
New maps and saved/reopened viewers belong to disposable projects using the
supported saving API. FITS, immutable PNG sets, normal preferences, the maintained
template and selection outlines are preserved.

Existing approximate-colour and FITS/particle occlusion limits remain accepted.
No new large-cube FPS, native Linux, other-backend, headset or installed-extension
run was performed. The earlier non-reproducible Vulkan device-loss report remains
unresolved. Additional FITS supersampling is not implemented.

## Release and continuity

Development remains on `phase3-project-assets`. This work authorises local
commits, with no push, installed extension or release ZIP update. The public beta
is the sole origin. Phase 5 remains accepted at `phase-5-complete`, and main
retains Phase 2. [Git scope](LOCAL_GIT.md),
[storage](phase5-developer-tools/stage27/README.md).
