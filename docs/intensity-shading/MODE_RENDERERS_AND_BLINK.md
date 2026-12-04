# Mode renderers and Eevee Blink mode — 4 December 2026

The mode/status behaviour below is accepted. A subsequent bounded assignment
makes GPU the new-viewer default and implements the nearby renderer control and
explicit return prompts. [Current default/return behaviour](GPU_DEFAULT_AND_RETURNS.md).

Rhys's source-finding tests supersede the experimental Direct GPU 2D route.
The 3D cursor, axes, wireframe visibility and selection were not adequately
covered by its bounded rendering checks. Further 2D GPU repair is outside this
assignment. Ordinary 2D viewing now uses Eevee.

**Automatic renderer switching applies only to 2D/3D mode changes.** Other
renderer restrictions retain their existing confirmation behaviour. No new
automatic fallback policy or additional renderer toggle was introduced.

## modes.py and runtime.py

The mode lifecycle remembers the actual renderer when leaving 3D. Entering 2D
from Direct GPU selects Eevee and shows "Switched to Eevee for 2D" in "Main data
controls". Returning to 3D restores the remembered renderer without a new ready
message. Previously accepted GPU colour approximation is also remembered, so
the automatic round trip does not discard that choice.

Starting from Eevee retains Eevee in both modes. Normal mode changes preserve
the preceding loading/status text instead of replacing it with "2D view ready"
or "3D view ready". Intermediate preparation messages and genuine load/error
messages remain. A changed status while working in 2D is retained on return,
rather than overwritten with an old loading message.

The same completion policy handles cached geometry, first-time construction,
separate mode image sets and restoration from a quick 2D preview. Unavailable
3D settings can still prevent GPU restoration, with the reason shown. Failed
staged builds keep their preceding renderer and mode.

An older saved experimental 2D GPU project is normalised to Eevee on opening,
with GPU remembered for 3D. Repeated startup setup preserves the change notice.
The remembered choices use scene-owned properties and survive normal project
serialization. No project save implementation was changed.

## volumes.py and ui.py

"Blink mode" appears immediately above the multi-volume file browser in 3D.
The tooltip is exactly:

> Only show one volume at a time. Overlaying multiple regions requires Eevee.

In Eevee it is optional. Enabling it reduces visible volumes to one, preferring
the active visible volume. Showing another volume with its eye hides the
preceding one. Turning Blink mode off keeps the current visibility choices and
permits several eyes to be enabled. It does not expose every loaded cube at once.

Direct GPU forces the property on and disables the checkbox. It remains enabled
when subsequently choosing Eevee, where it can be unticked. The policy does not
apply to 2D overlays. It also does not replace the two-source opacity/colour
behaviour of "Multi component", where the checkbox is disabled.

The velocity and heightfield controls again use standard Blender checkboxes
with the label adjacent to the checkbox. The velocity UI property delegates to
the existing GPU-setting confirmation before changing the underlying saved
velocity setting. Cancel keeps Direct GPU and leaves velocity colouring off.
Heightfields run in native 2D/Eevee and need no renderer confirmation there.

## direct_gpu.py and encoding_controls.py

Only 3D collections are considered GPU sources. Eligibility rejects 2D before
the experimental plane renderer can draw, and the renderer menu is disabled in
2D. Native cursor, axes, wireframe and selection drawing therefore share the
existing Eevee route. The experimental shader and original evidence are retained
as history, not exposed as a viewing option.

Selecting GPU enforces Blink mode. A renderer change also invalidates pending GPU
fallback requests, preventing an old deferred prompt from appearing after the
mode has already selected Eevee. Actual GPU errors retain their existing explicit
Eevee/Cancel handling. The former 2D material-transparency compatibility guard is
removed because that GPU route is no longer available.

## image_variants.py, loading_shortcuts.py and jobs.py

Asynchronous mode jobs retain the status preceding preparation and run the same
renderer completion logic after a successful assembly. Their final summary
keeps that result rather than overwriting it with a ready message. Non-mode
volume assemblies report "Volumes updated". Ordinary data-loading summaries
retain their projection/loading information while work is running. A completed,
fully successful 3D load now clears its panel summary, with the loaded projections
still recorded in the console. Partial/missing data and 2D summaries are retained.

## gpu_preparation.py, jobs.py and progress.py: status follow-up

Rhys accepted the mode/Blink behaviour, then reported that "Preparing GPU view:
ZY" could remain after entering 2D and cover the renderer notice. GPU preparation
restored the viewport but omitted its temporary status. It now restores the
preceding status on completion and failure, provided the current message is
still its own. A newer diagnostic is retained.

Completed 3D import summaries clear as described above. An intentionally blank
status also survives separate-image mode assembly instead of becoming "Volumes
updated". Clearing the panel no longer prints an empty status line to the console.

Fourteen focused checks pass using actual 3D/2D preparation redraws, first-time
2D construction, injected draw failure, a newer diagnostic and summary edge
cases. [Receipt](mode-renderer-evidence/status.json),
[log](mode-renderer-evidence/status.log),
[clear 3D status](mode-renderer-evidence/3d-clear.png) and
[retained 2D notice](mode-renderer-evidence/2d-notice.png).
The two screenshots were inspected. The preceding 104-check policy/Blink suite
was not repeated for this status-only follow-up.

## check_renderer_modes.py and retained checks

Blender 5.2.1 / RTX 2060 / OpenGL checks use isolated resources and numbered runs
under `../Beta Release Testing/P60/`:

| Check | Result |
| --- | --- |
| Mode controls, status preservation, separate images, native region selection, velocity cancellation and two-volume Blink mode | 43 assertions passed |
| Reopening an older 2D GPU project, GPU return and accepted colour approximation | 12 assertions passed |
| Production scientific-map material/transparency controls with a native selectable wireframe region | 4 assertions passed |
| Existing GPU failure/confirmation suite | 19 assertions passed |
| Existing renderer/interface transition suite | 26 assertions passed |

Receipts: [policy](mode-renderer-evidence/policy.json),
[legacy project](mode-renderer-evidence/legacy.json),
[map display](mode-renderer-evidence/map.json),
[confirmation](mode-renderer-evidence/confirmation.json),
[transitions](mode-renderer-evidence/transition.json).
The map uses a tiny synthetic image with the production material, appearance
callbacks and legend. It verifies display/selection and absence of the old GPU
popup, not integrated-flux calculation. A region was picked through the actual
viewport selection operator at a projected wireframe edge.

Screenshots inspected: [native 2D with a map and region](mode-renderer-evidence/native-2d-map.png),
[Eevee Blink mode](mode-renderer-evidence/blink-eevee.png),
[forced GPU Blink mode](mode-renderer-evidence/blink-gpu.png),
[velocity checkbox](mode-renderer-evidence/velocity-checkbox.png),
[heightfield checkbox](mode-renderer-evidence/height-checkbox.png) and
[velocity confirmation](mode-renderer-evidence/velocity-confirmation.png).

The test controller is `tools/run_renderer_modes.ps1` with `-Check policy`,
`legacy`, `map`, `confirmation` or `transition`. It prepares an isolated profile
before trusted startup, enables event simulation only for the test process and
checks path length. Early harness runs corrected the coordinate type, region
naming, edge picking, panel-tab refresh and synthetic map metadata. Their logs
remain under P60. The reopening notice was also corrected when repeated startup
setup initially overwrote it.

The P55 project and P59 legacy recovery file were opened without saving. Inputs,
shared images, project assets and normal preferences were not rewritten. No new
FPS benchmark, reduction-science test, Vulkan or native Linux check was run. The
existing 3D shader calculations were not changed.

## Remaining Eevee requirements

There are six main user-facing 3D situations, in addition to the automatic 2D
policy:

| Situation | Current handling |
| --- | --- |
| Simultaneous multi-volume overlays | GPU forces Blink mode. Eevee permits Blink mode to be disabled. |
| Separate sources for opacity and colour ("Multi component") | Existing confirmation before changing renderer. |
| Velocity colouring with one volume | Existing confirmation through the standard checkbox. |
| Half precision FITS textures | Existing confirmation. |
| Solid/Wireframe viewport shading (rather than Material Preview/Rendered) | Existing confirmation/compatibility handling. |
| VR | Existing confirmation. |

Advanced Blender conditions remain: Direct GPU requires the Eevee native render
engine. Colour curves/white balance and non-standard colour management have their
existing restrictions or explicit approximate-colour choice. Shared scene
objects can also fail GPU eligibility. Missing data, loading, background rendering
and temporary Eevee figure capture are lifecycle conditions, rather than extra
display toggles to add.

The most useful candidates for any later nearby renderer controls would be
"Blink mode" and velocity colouring. Half precision is already beside the
renderer controls. The other situations appear less frequent. This is a
placement assessment for that stage. Rhys subsequently authorised the renderer
menu beside Blink mode and return prompts for half precision, shading and VR.
Those are implemented in the linked follow-up. GPU velocity colouring remains
deferred and its existing behaviour is unchanged.
