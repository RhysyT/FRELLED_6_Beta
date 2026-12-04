# Current handoff — mode renderers and Blink mode, 2026-12-04

## Scope and next action

Rhys's source-finding tests supersede the experimental Direct GPU 2D route.
He reported missing cursor/wireframe overlays, incorrect axes, selection problems
with regional maps and a misleading transparency fallback popup. Further GPU 2D
repair is outside the assignment. Normal 2D viewing now uses native Eevee.
[Implementation, checks and remaining restrictions](intensity-shading/MODE_RENDERERS_AND_BLINK.md).

**Automatic switching applies only to 2D/3D mode changes.** Other restrictions
retain their existing confirmations. Leaving 3D remembers its actual renderer.
Entering 2D from GPU selects Eevee and shows "Switched to Eevee for 2D" in
"Main data controls". Returning to 3D restores the preceding renderer without a
ready message. An accepted approximate-colour choice is remembered too. Starting
from Eevee stays with Eevee in both modes. Normal mode changes preserve loading
status instead of replacing it with "2D view ready" or "3D view ready".

Cached geometry, first-time construction, separate mode image assemblies and
quick-preview restoration share the completion policy. Failed staged changes
retain their previous renderer. Older saved experimental 2D GPU projects reopen
in Eevee with GPU remembered for 3D, and announce the change. The renderer menu
is disabled in 2D. Unavailable settings can still prevent GPU restoration, with
an explanation. No other automatic renderer fallback was introduced.

**Blink mode** is a standard checkbox immediately above the multi-volume file
browser in 3D. Eevee permits it to be enabled or disabled. Enabling it keeps one
visible volume, preferring the active visible one. Selecting another eye hides
the preceding volume. Disabling it retains the present choices and allows
additional eyes to be enabled. GPU forces it on and disables the checkbox.
It remains on after choosing Eevee, where it can be disabled. It does not apply
to 2D overlays or replace the separate-source Multi component behaviour.

Velocity and heightfield controls again use standard checkboxes with adjacent
labels. The velocity checkbox still asks before changing from GPU, and Cancel
keeps GPU with velocity disabled. Heightfields run in native 2D/Eevee. Renderer
changes invalidate stale pending fallback requests.

Rhys accepts mode restoration, native 2D source finding, Blink mode and checkbox
layout. The status follow-up now clears completed GPU preparation and full 3D
load messages, preserving the Eevee notice in 2D.

**Next:** Rhys reviews the status correction. The report inventories six main
user-facing 3D reasons to use Eevee. A menu beside Blink mode, GPU velocity
colouring on Standard and return-to-GPU prompts remain questions, not implementation
assignments. Additional renderer controls need a separate decision.
Direct GPU figures remain a separate assignment. Figures/animations still use
the existing temporary Eevee capture route. No installed extension, release ZIP,
public Help, renderer default or remote branch was updated.

## Rendering paths and accepted behaviour

Eevee remains the default renderer and Standard the default intensity method.
Rhys reports essentially correct 3D viewing, occlusion and transparent-isosurface
appearance, with performance generally superior to Eevee. Maximum is under
consideration as the default after further checks. **The default is unchanged.**

Perspective opaque depth uses scaled reciprocal camera distance, retaining
precision with the existing 0.001/10000 clipping range. Standard uses ordered
slices and its accepted legacy material recognition. Maximum selects the largest
encoded scalar with existing slice geometry and applies the display transfer.
Other reductions retain rays. Exact Median, unweighted Sum, finite masks and full
spatial resolution remain. This task does not change those shader calculations.
[Occlusion and Maximum](intensity-shading/OCCLUSION_AND_MAXIMUM.md),
[perspective repair](intensity-shading/PERSPECTIVE_FIXES.md).

Live levels, independent colour/opacity ranges, logarithmic mapping, brightness,
contrast, tint and clipping remain. Sum has expanded live limits. Auto data levels
uses the central 98% of finite projected intensities. Rhys selected projected
Maximum as the fitting reference for Eevee and Standard. Export range policy and
manual negative-range override remain accepted. No shared PNG or bundle is
rewritten for finite masks. Older data without masks needs its original FITS once.
[Loading policy](phase5-developer-tools/stage29/ENCODING_AND_LOADING.md).

Renderer/intensity changes remain locked through the first ready draw. Genuine
GPU drawing failures retain explicit Eevee/Cancel handling. Other feature
confirmations and colour-approximation consent remain. Session auto-perspective
remains disabled. [Transition lock](intensity-shading/TRANSITION_LOCK.md).

## Validation and practical limits

The preceding policy suite passed 104 assertions on Blender 5.2.1 / RTX 2060 /
OpenGL: 43 policy/Blink checks,
12 older-project/colour-choice checks, four map-display/selection checks, 19 GPU
confirmation checks and 26 renderer transition checks. A wireframe region was
picked through the actual viewport selection operator over visible FITS. A tiny
synthetic image uses the production scientific-map material, transparency controls
and legend. It tests display/selection and absence of the old GPU popup, not flux
calculation. Native cursor/axes and checkbox/Blink screenshots were inspected.
The latest status-only follow-up passes 14 focused checks, including actual GPU
view preparation, the retained 2D notice, draw failure and newer-diagnostic
preservation. Its screenshots were inspected. The 104-check suite was not repeated.

Resources and numbered outputs are isolated beneath ../Beta Release Testing/P60/.
The retained P55 project and P59 legacy recovery file were opened without saving.
FITS inputs, shared PNGs, project assets and normal preferences were not rewritten.
Earlier harness failures and metadata corrections remain in P60. No new FPS,
reduction-science, native Linux or Vulkan check was run. Prior numerical and
production evidence remain linked from their feature reports.

The non-reproducible VLAGPS Maximum-to-Standard VK_ERROR_DEVICE_LOST report remains
unresolved. Resource lifetime, transient memory pressure and driver faults remain
hypotheses. The interface lock is not a diagnosed Vulkan repair. General 3D
transparent sorting and overlay occlusion remain bounded limitations.

## Release and continuity

Development remains on phase3-project-assets. Phase 5 is accepted at
phase-5-complete and main retains Phase 2. The public beta repository is the sole
origin. No push is authorised. [Git scope](LOCAL_GIT.md).
The [pre-change handoff](CURRENT_ARCHIVE_2026-12-04_PRE_MODE_RENDERERS.md) and
[superseded flat GPU experiment](intensity-shading/FLAT_2D.md) retain history.
Preserve supplied FITS, immutable PNGs, project assets and selection behaviour.
[Storage](phase5-developer-tools/stage27/README.md).
