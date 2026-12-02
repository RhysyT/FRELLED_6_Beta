# Interface locking during renderer and intensity changes

2 December 2026. Rhys requested interface locking after reporting a Vulkan
device-loss error when changing Maximum to Standard on VLAGPS. This is input
isolation, not a diagnosis or claimed repair of the Vulkan failure. He chose to
retain the automatic export-range policy. Figures and flat 2D Direct GPU support
remain the next user-initiated conversation, not part of this implementation.

## `viewer/renderer_transition.py`

A shared modal transition guards the renderer and intensity-shading menu actions.
It enters the existing FRELLED busy state and paints the disabled controls before
changing properties. Mouse buttons, wheel navigation and keyboard shortcuts in
the initiating window are consumed while the new renderer prepares.

The lock remains through the first ready draw in that window's 3D views, including
GPU projection-cache warming. A brief final interval consumes queued input before
controls are enabled again. It does not impose a new GPU synchronization/readback
or change renderer resources, output values, user keymaps or preferences.

Escape/right-click can cancel before properties are applied. A preparation failure
releases the guard for the existing Eevee confirmation. Setup failures, file loading
and unregistration clean up the modal timer, draw callback, busy flag and cursor.
Background operation and direct property assignments keep their synchronous route.
Operators are scoped to FRELLED scenes. Other Blender windows retain their native
input handling, while FRELLED panels share the existing application busy state.

## `viewer/operations.py`, `encoding_controls.py` and `auto_data_levels.py`

The transition participates in `operations.busy()`, reusing the existing panel
styling that disables controls. Both menu operators reject overlapping operations.
The intensity operator retains its undo flag. Confirmed Eevee changes also apply
a readiness guard when another FRELLED job is not already providing a busy state.
The existing approximate-colour and hard-failure confirmation choices remain.

## `viewer/projection_gpu.py`

The Median tooltip retains its header and method description, followed by Rhys's
requested line:

> Warning : can be much slower than the other shaders.

No help entry, export range, default method or scientific calculation was changed.

## `tools/check_renderer_transition.py`

The native Blender check exercises actual modal operators and redraws with the
retained P55 M33 project. It checks deferred property application, disabled controls,
overlapping-operation polls, consumption of mouse/wheel/keyboard events, GPU/Eevee
completion, Maximum/Median/Standard switching, cancellation and injected failures.
It also verifies setup-error cleanup, ordinary-scene exclusion and the tooltip.

The first run used an event timer attribute that Blender 5.2 does not expose.
The corrected guard uses its TIMER event type. The failed process was closed after
its logs were retained under P58. The disabled and enabled interfaces were inspected.

The final transition suite passes **26 checks**. The existing GPU confirmation
suite passes **19 checks** with the guard integrated. No scientific shader or
performance suite was rerun for this UI-only change.
[Transition checks](transition-evidence/checks.json),
[confirmation checks](transition-evidence/confirmation.json),
[disabled interface](transition-evidence/disabled.png),
[enabled interface](transition-evidence/enabled.png).

All outputs/configuration are isolated under `../Beta Release Testing/P58/`.
The P55 project was not saved. Supplied FITS, PNG caches, project assets, installed
extension and normal preferences were not changed. Checks use OpenGL, so they do
not establish that Vulkan device loss is resolved. No push or release is authorised.
