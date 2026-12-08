# Current handoff — Stage 40 numerical checks and full-run handoff, 8 December 2026

## Scope and next action

Rhys accepts the Direct GPU offscreen export route after testing standard 3D
stills, 3D turntables, 2D heightfields and maps with annotations. He also confirms
the preceding four refinements: sensible Altitude dragging, project selection
from the movie browser, the selected live animation shader and blackground.
[First refinement batch](intensity-shading/STAGE40_REFINEMENTS.md).

**Accepted:** region maps now follow their parent's automatic 2D slice visibility.
Rhys also reports that Normalised min/max dragging is much improved. The drag
step has now been halved again as requested and is ready for review.

Rhys's final requested review is complete: all **190 regression entries** have
been source-reviewed for safety and relevance. The **26 affected entries** have
current passing results, including required fixtures/consumers. The remaining
164 entries are unrun. Native Eevee expectations are explicit, GUI startup and
captures are corrected, and fresh-fixture GPU coverage is wired into the suite.
The inventory accounts for 664 tools. [Review and evidence](regression-suite/2026-12-08/README.md).

The working-folder popup uses Preferences as its parent, with 15 native-window
checks passing. [Popup repair](stage45-direct-install/WORKING_FOLDER_POPUP.md).
Agreed next: add the independent reduction-value check, enforce the existing
depth assertions, validate these changes, then run the full suite in a fresh
isolated folder. [Fresh-conversation handoff](regression-suite/2026-12-08/NEXT_RUN_HANDOFF.md).
Stage 40 remains open. No release build or push was performed.

## Map controls and visibility

`mapping.py` supplies Normalised minimum/maximum aliases with a 0–1 soft range
and a further-halved drag step (0.5). Image maps, contours and surfaces share
their original saved values. Actual mode and generation validation retain their
existing behaviour.

`regions.update_visibility` records the existing frame-dependent region result
separately from manual figure hiding. `component_visibility.py` gates region-owned
maps using that result, resolving ownership from objects or their collections.
Axes, colour bars, legend visibility and main-axis replacement follow the gate.
Legend/axis updates occur synchronously, including in animation workers.
Existing slice geometry, sparse-index rules, master controls and ordinary
annotation policy remain.

## FITS selection and edit mode

The 8 December reproduction used default "Load data", enabled FITS selection,
entered Edit Mode, selected Maximum and returned to Object Mode. The native
visibility switch existed and its factor still said "hidden", but
`lookup_transfer.route` had connected native appearance directly to the group
output. The GPU method was selected correctly underneath an unwanted Eevee draw.

`native_fits.appearance_input` now keeps appearance routing upstream of that
switch. Both lookup construction and subsequent routing use it. Hidden-state
checks inspect the actual output connection, and suppression can repair a bypass
left by the preceding implementation. Eevee restoration retains the selected
native appearance. No fallback eligibility or confirmation policy changed.

The preceding selection repair uses transparent native shaders for selectable
or edited FITS meshes, retaining picking, vertices and outlines. Locked meshes
keep the cheaper Bounds route. Eevee, captures, saves and unregistering restore
native appearance.

`slice_mesh.py` snapshots live BMesh coordinates and UVs into Python records
without Blender mesh allocations. Standard, velocity and reduction readers use
this route while editing. Geometry stamps detect changes. Orbiting retains the
edited stack, and projection selection resumes in Object Mode. Original
quad-slice topology is still required.

## Export and accepted renderer behaviour

Figures and animations retain all six intensity methods, velocity colours,
cameras, clipping, axes, annotations and backgrounds. Direct GPU output supports
4096 pixels per side, with 3840 × 2160 checked. Colour management is applied once.
Native Eevee exports and existing image/movie encoding remain.
[Export report](intensity-shading/GPU_EXPORT.md).

Camera recording keeps the GPU preview between captures and restores native
suppression before redraw. Blackground depth includes visible map bounds.
Altitude's degree range is repaired for new/existing cameras. The movie-path
operator resumes after project declaration, saving and any image-placement choice.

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

The editing repair's focused suite passes **41 assertions**, including exact
FITS pixel agreement across all six methods before/during/after Edit Mode.
Related selection/map, velocity, failure-dialog, mode and export checks passed
331 assertions at that checkpoint. The new maintained GPU entries also pass
against fresh run-owned fixtures. This is separate from the latest bounded
26-entry regression selection and does not establish a full-profile pass.

The 8 December slider-only run passes **9 checks**, including a native 24-pixel
drag changing each endpoint by approximately 0.08, half the previous 0.16. Only
the slider adjustment was checked in this follow-up. Object editing was deferred.

The preceding four-refinement suite passed 21 at its own checkpoint and was not
repeated here. Earlier editing checks selected methods before entering Edit Mode
and checked nonempty output, which did not detect the native accumulation draw.

Runs use numbered disposable folders below `../Beta Release Testing/P65/`,
`P64/` and `P62/`, with isolated Blender resources, management settings and an
image repository. P65's final default loads use their own declared projects.
The retained P55 blend is not overwritten and its hash is checked. One preliminary
diagnostic added a new PNG bundle alongside that test fixture, without replacing
its earlier bundle. The repair report records this. New saved viewers use the
supported saving API. FITS, normal preferences, the maintained template and
selection outlines are preserved.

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
