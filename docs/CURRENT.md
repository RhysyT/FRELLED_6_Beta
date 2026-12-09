# Current handoff — Gallifrey check and closing-warning repair, 9 December 2026

## Scope and next action

Rhys confirms successful Gallifrey Linux installation/upgrade, working-folder
popup ownership, all new shaders, GPU defaults, 2D/3D switching, manual renderer
changes, save/reopen and turntables. He also confirms that the supplied synthetic
FITS-sequence animation executed entirely as expected.
[Native report and closing-warning repair](release-candidate-2026-12-09/closing-warnings/README.md).

A small `viewer.unregister` guard should prevent the reported closing exception
when Blender has already removed a tracked native panel. The focused regression
reproduces the old failure and passes 42 assertions after repair, including normal
disable/re-enable. The keymap preferences notice is informational and unchanged.
No native Linux rerun of the repaired code or full-profile rerun was performed.

Both exact platform ZIPs pass delivery audits: **36 Windows and 38 Linux checks**,
with all 385 protected files unchanged. The manual export passes 53 pages,
269 HTML references and zero warnings. Twenty further checks verify the public
download selection, checksums, matching manuals/changelogs and backup exclusion.
Candidate **6.0.0-beta.20261209.1**, built from **dbe1e41**, remains under
`../Beta Release Testing/B4/r68/`, with the public manifest and manual tree under
`../Beta Release Testing/R49/r68/`. These ZIPs do not yet include the shutdown fix.
[Candidate report](release-candidate-2026-12-09/README.md).

Rhys now requests patching the existing candidate archives with the shutdown
guard, without a full rebuild. [Patch operation](release-candidate-2026-12-09/patch/README.md).
Rhys confirms the current changelog is final. Its 8 December entry remains untouched.
No installed-extension change, push, tag, upload or hosting update is authorised.

The 8 December suite had **191 entries**, with **184 passed, 5 failed and
2 blocked** in its full run. Focused follow-ups supplied passing evidence for
all entries. That checkpoint predates today's cleanup-only change.
[Regression evidence](regression-suite/2026-12-08/full-run/README.md).
The working-folder popup's Preferences ownership also passes 15 native-window
checks. [Popup repair](stage45-direct-install/WORKING_FOLDER_POPUP.md).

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

`display_animation_worker.py` holds the existing GPU preview suspension context
between frame captures, when temporary FITS images may be absent. Explicit GPU
captures bypass the pause. The reproduced sequence case, GPU/particle exports,
template workers and extended/cancellation checks passed after repair.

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

`gpu_reductions` runs the numerical-only intensity check without its historical
viewer integration. Its 397 assertions include 270 independent NumPy reduction
comparisons and FITS finite masks. `gpu_opaque_perspective` now requires its
existing 32 Standard/Maximum depth comparisons. Both pass in focused and full
runs. Largest differences were about 3.5 × 10⁻⁶ in reduction values, one depth
sample and 10 mismatched pixels of 12,065, within unchanged limits.

Earlier focused evidence includes **41 editing assertions**, with exact FITS
pixels across all six methods before/during/after Edit Mode, and **9 slider
checks**. A native 24-pixel drag changes each endpoint by about 0.08. Retained
P65/P64/P62 runs and their fixture-preservation limits remain in the
[editing](intensity-shading/STAGE40_EDIT_TRANSITIONS.md),
[selection](intensity-shading/STAGE40_SELECTION_AND_MAPS.md) and
[refinement](intensity-shading/STAGE40_REFINEMENTS.md) reports.

Regression products remain under `../Beta Release Testing/P68/`. Closing checks
and the tiny sequence use `P69/`, with isolated resources and unchanged unrelated
user edits. Detailed path and preservation evidence remains in the feature
reports. The [source review](regression-suite/2026-12-08/README.md) is retained.

Existing approximate-colour and FITS/particle occlusion limits remain accepted.
No new large-cube FPS, other-backend, headset or installed-extension automation
was performed. Gallifrey validation is Rhys's manual report. The earlier
non-reproducible Vulkan device-loss report remains
unresolved. Additional FITS supersampling is not implemented.

## Release and continuity

Development remains on `phase3-project-assets`. The initial candidate ZIPs are
prepared. Publishing remains pending the shutdown-fix rebuild, changelog refresh
and archive audits. The public beta is the sole origin. Phase 5 remains
accepted at `phase-5-complete`, and main retains Phase 2. [Git scope](LOCAL_GIT.md),
[storage](phase5-developer-tools/stage27/README.md).
