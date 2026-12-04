# Current handoff — explicit renderer dialog choices, 2026-12-04

## Scope and next action

Rhys accepts the native Eevee 2D policy, remembered 3D renderer, Blink mode,
standard checkboxes, corrected status messages, GPU defaults and return controls.
**Direct GPU is the new-viewer default**, with
**Standard accumulation** retained as the default intensity shader. Explicit
stored renderer/intensity choices remain. The maintained empty template has
neither choice stored, so no blend-file edit was needed.
[Implementation and evidence](intensity-shading/GPU_DEFAULT_AND_RETURNS.md).

A renderer dropdown now sits beside "Blink mode" in the 3D multi-volume panel,
using the same operator as the original renderer control. "Multi component"
is disabled under GPU and its tooltip states that it requires Eevee. In component
mode the renderer controls stay at Eevee. Returning to "Multi volume" permits
GPU selection again. These normal component controls no longer need a
renderer-choice popup.

The existing entry confirmations remain for half precision, simplified viewport
shading and VR. Accepting a temporary switch from GPU records why Eevee was
selected and preserves accepted colour approximation. Disabling half precision,
selecting "Full data"/"Fully rendered", or ending VR can offer "Restore Direct
GPU?". "Restore Direct GPU" restores GPU through the existing first-ready-draw
lock. "Continue with Eevee" keeps Eevee and the newly selected
precision/shading/stopped-VR state. Recommended renderer actions are on the
right. The return choice remains pending after outside clicks or Escape.
Blender's native dismissal queues the same offer again until a button is chosen.

Return offers require compatible 3D FRELLED settings. Other blockers defer the
offer. Overlays with several visible volumes and component mode prevent an offer
that would hide the current display. Explicit renderer choices, including
explicitly choosing Eevee again, clear the remembered return. Native compatibility
fallback confirmations for half precision, shading and VR also record this intent.
Genuine GPU-error fallback handling is unchanged. Stale requests and queued
callbacks are invalidated on load/undo/redo/unregistration or scene removal.

**Velocity colouring is unchanged.** It still needs Eevee and retains its existing
confirmation. Disabling it does not gain a return prompt. GPU velocity support is
a later assignment only after the current changes are verified.

**Next:** Rhys reviews the final dialog refinements. Velocity shading is for the
next user-initiated conversation. A real
headset/server stop/disconnect check remains necessary. The automated VR checks
simulate session state and native-toggle callbacks. No headset or XR server was
started. No installed extension, release ZIP or remote branch was updated.

## Accepted mode and rendering behaviour

Automatic renderer switching remains confined to the accepted 2D/3D policy.
Entering 2D from GPU selects Eevee and shows "Switched to Eevee for 2D" in "Main
data controls". Returning to 3D restores its renderer without a ready message.
Accepted approximate colour is retained. Starting from Eevee stays with Eevee.
The renderer menu is disabled in 2D. Empty viewers follow this policy too.
GPU drawing and return prompts do not activate in ordinary Blender scenes.

GPU view preparation restores its preceding status, including the 2D notice,
when its own temporary message is still current. Newer diagnostics are retained.
A completed full 3D load clears its panel summary, with projection details kept
in the console. Partial/missing data and actual loading progress remain useful.
[Mode/status implementation](intensity-shading/MODE_RENDERERS_AND_BLINK.md).

Blink mode is optional in Eevee and forced on under GPU. Enabling it keeps one
visible volume, preferring the active visible one. Selecting another eye hides
the preceding volume. Disabling it retains present choices and permits additional
eyes. It does not apply to 2D overlays or replace Multi component behaviour.

Rhys reports essentially correct 3D GPU viewing, occlusion and transparent
isosurfaces, with performance generally superior to Eevee. Standard uses ordered
slices and its accepted legacy material recognition. Maximum selects the largest
encoded scalar with existing geometry and applies the display transfer. Other
reductions retain rays. Exact Median, unweighted Sum, finite masks and full spatial
resolution remain. Perspective opaque depth uses scaled reciprocal camera distance.
No scientific shader calculations changed in this task.
[Occlusion and Maximum](intensity-shading/OCCLUSION_AND_MAXIMUM.md),
[perspective repair](intensity-shading/PERSPECTIVE_FIXES.md).

Live levels, independent colour/opacity ranges, logarithmic mapping, brightness,
contrast, tint and clipping remain. Auto data levels uses the central 98% of finite
projected intensities. Projected Maximum remains its fitting reference for Eevee
and Standard. Export range policy and manual negative-range override remain.
Figures/animations retain their temporary Eevee capture route. GPU figure export
is a separate assignment. [Loading policy](phase5-developer-tools/stage29/ENCODING_AND_LOADING.md).

## Validation and practical limits

The new checks pass on Blender 5.2.1 / RTX 2060 / OpenGL: defaults and the actual
empty template, native return accept/cancel, multiple blockers, manual choices,
two-volume/component assembly, stale requests, callback cleanup and simulated
VR start/stop/external termination. Existing GPU failure/confirmation and
renderer-transition suites were rerun. Receipts and counts are in the feature
report. Dropdown, component and return-popup screenshots were inspected.
The dialog follow-up passes 68 assertions (10 native dialog checks, 39 return
checks and 19 GPU failure checks). Both button orders and the prompt after an
outside click were inspected. Native dismissal re-presents the same pending
offer near the pointer, so its position can shift. Explicit choices close it.
The cosmetic follow-up adds Rhys's four action-specific tooltips and native
green return buttons, with the right action brighter. The 10 native dialog
checks passed again (P60 `dialogs-r13`), and the green buttons were inspected.

Resources and numbered outputs remain isolated beneath ../Beta Release Testing/P60/.
The P55 project and empty template were opened without saving. FITS, shared PNGs,
project assets and normal preferences were not rewritten. Existing technical
manual paragraphs were corrected for the new default/control policy. Prior
mode/status evidence remains in its reports. No new FPS, numerical intensity,
native Linux or Vulkan run was performed.

The non-reproducible VLAGPS Maximum-to-Standard VK_ERROR_DEVICE_LOST report remains
unresolved. Resource lifetime, transient memory pressure and driver faults remain
hypotheses. The interface lock is not a diagnosed Vulkan repair. General 3D
transparent sorting and overlay occlusion remain bounded limitations.

## Release and continuity

Development remains on phase3-project-assets. Phase 5 is accepted at
phase-5-complete and main retains Phase 2. The public beta repository is the sole
origin. No push is authorised. [Git scope](LOCAL_GIT.md).
The [pre-default handoff](CURRENT_ARCHIVE_2026-12-04_PRE_GPU_DEFAULT.md) retains the
preceding state. Preserve FITS, immutable PNGs, project assets and selection.
[Storage](phase5-developer-tools/stage27/README.md).
