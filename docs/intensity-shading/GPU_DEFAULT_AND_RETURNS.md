# GPU default, multi-volume controls and return prompts — 4 December 2026

Direct GPU is now the default renderer for new viewers. Standard accumulation
remains the default intensity shader. Explicit stored renderer and intensity
choices are retained. The maintained empty template has neither property stored,
so the source defaults apply without changing its blend file.

This implements Rhys's next bounded scope after acceptance of the mode/status
changes. Velocity colouring remains unchanged and still requires Eevee.

## encoding_controls.py

The renderer property default changes to GPU. The existing confirmations before
enabling half precision, simplified viewport shading and VR remain. Accepting a
temporary change from GPU records the reason and the accepted colour-approximation
choice. Failed/cancelled operations restore the preceding renderer and colour
choice. Starting an invocation clears a previously stored confirmation flag.

Disabling half precision through its checkbox can queue "Restore Direct GPU?".
The new setting is already applied. "Restore Direct GPU" changes renderer using
the existing first-ready-draw interface lock. "Continue with Eevee" keeps Eevee
and full precision.
The same confirmation operator serves the other return conditions below.

The entry/fallback footer reads "Cancel", then "Switch to Eevee". The return
footer reads "Continue with Eevee", then "Restore Direct GPU". Both use the
existing FRELLED native custom-footer pattern, with the recommended action on
the right and as the keyboard default. A separate internal choice operator
hands off the decision before the original dialog's cancellation callback runs.
The actual operation starts after the popup has closed, using the viewport's
window region rather than the temporary popup region.

Outside clicks and Escape do not consume a return offer. Native dismissal
requeues the same validated request after 0.01 seconds. The replacement dialog
is anchored near the current mouse position. Explicit footer choices consume
the offer. Entry confirmations retain their normal cancellation behaviour.

An explicit choice in either renderer dropdown clears remembered return intent,
including explicitly choosing Eevee while already using it. A stale prompt cannot
change or invalidate a later choice. Accepting the existing native compatibility
fallback for half precision, shading or VR records the same return intent.
Genuine GPU-error fallback handling remains unchanged.

## ui.py

A renderer dropdown sits beside "Blink mode" and uses the same global renderer
operator as the existing renderer control. The Blink checkbox remains forced on
under GPU. The dropdown stays available there so choosing Eevee is straightforward.

The "Multi component" tooltip ends with "(requires Eevee)." Its button is disabled
under GPU, and its operator rejects an incompatible direct API request without
opening a renderer-choice popup. In component mode, the renderer controls are
disabled at Eevee. Returning to "Multi volume" allows GPU to be selected again.
Both modes were exercised with two bindings of the supplied M33 cube.

Selecting "Full data" or "Fully rendered" can offer GPU after a confirmed temporary
switch for "Plain surface" or "Wireframe". The selected shading is already active
when the return prompt appears. "Continue with Eevee" retains it with Eevee. Velocity's existing
checkbox confirmation and lack of an automatic GPU return are unchanged.

## renderer_return.py

Scene-owned intent records are created only after an accepted GPU-to-Eevee change
for half precision, viewport shading or VR. They retain a unique token and an
accepted approximate-colour choice. Other features do not create these records.

Offers require a FRELLED scene in 3D with Eevee selected and GPU-compatible
settings. Another blocker defers the offer. Simultaneous visible overlays and
component mode also prevent an offer that would hide the user's current display.
Explicit renderer choices and "Continue with Eevee" consume the intent.

Queued prompts wait until the interface is available and recheck compatibility
when shown and accepted. Tokens protect later requests from stale dialogs.
Timers and pending dialogs are invalidated on load, undo/redo or unregistration.
Removing a scene also releases its queued callback. These are native Blender
confirmations, not automatic renderer changes.

## vr_view.py and recreation.py

Starting VR retains the existing Eevee confirmation. The session-state query is
shared with GPU eligibility and the new return observer. Stopping through FRELLED
requests a return when the XR session has ended. The observer also covers a
session ended through native XR controls or server termination, including an
asynchronous stop. The existing fitted pose, landmarks, scale and tracking setup
are unchanged.

## modes.py, runtime.py and direct_gpu.py

Empty viewers now receive the same renderer policy as loaded projects. GPU/Blink
is correctly shown in a new empty 3D viewer. Entering 2D still selects Eevee with
the accepted notice, and returning to 3D restores its renderer. Pending explicit
return intent can be reconsidered when returning to 3D if it was deferred in 2D.

The new default does not activate custom drawing or return prompts in ordinary
Blender scenes. Existing material, transfer and intensity-reduction calculations
were not changed. The 2D/status policies remain as previously accepted.

## check_renderer_returns.py and validation

Blender 5.2.1 / RTX 2060 / OpenGL checks under the isolated P60 profile:

| Check | Result |
| --- | --- |
| Native return confirmations, accept/cancel, blockers, manual choice, stale tokens and simulated VR lifecycle | 39 passed |
| Actual empty template, defaults, explicit Eevee and ordinary Blender scenes | 9 passed |
| Two-volume Blink/component controls and prompt/timer cleanup | 23 passed |
| Accepted native half/shading/VR compatibility fallbacks and unchanged actual-error handling | 10 passed |
| Existing GPU failure/confirmation suite | 19 passed |
| Existing renderer/interface transition suite | 26 passed |

Total: **126 assertions passed**. Receipts:
[returns](gpu-default-evidence/returns.json),
[defaults](gpu-default-evidence/defaults.json),
[controls](gpu-default-evidence/controls.json),
[native compatibility](gpu-default-evidence/native-returns.json),
[confirmation](gpu-default-evidence/confirmation.json),
[transitions](gpu-default-evidence/transition.json).
[Return log](gpu-default-evidence/returns.log),
[controls/cleanup log](gpu-default-evidence/controls.log).

Inspected screenshots:
[GPU controls](gpu-default-evidence/multi-gpu.png),
[Eevee controls](gpu-default-evidence/multi-eevee.png),
[component controls](gpu-default-evidence/multi-component.png),
[half return](gpu-default-evidence/half-return.png),
[Full data return](gpu-default-evidence/material-return.png),
[Fully rendered return](gpu-default-evidence/rendered-return.png),
[simulated VR return](gpu-default-evidence/vr-return.png).

The VR test substitutes session state, native toggle and initial fitting callbacks.
It exercises FRELLED's actual confirmation, intent, observer and return operators,
including simulated external termination. **No headset or real XR server was
started.** Native VR stop/disconnect behaviour still needs Rhys's hardware check.
No new FPS, numerical intensity or native Vulkan/Linux run was needed for these
control changes. The scientific shader calculations remain unchanged.

The controller supports `-Check returns`, `defaults` and `controls` in
`tools/run_renderer_modes.ps1` (also `-Check native-returns`). It uses the established external Blender, isolated
existing resource directories and numbered runs beneath `../Beta Release
Testing/P60/`. Successful sources are returns-r1, defaults-r2, controls-r4,
native-returns-r1, confirmation-r2 and transition-r2. An early scene-removal
fixture lacked the supported colour settings and was corrected. Its asynchronous
cleanup check was also changed to wait for completion. Failed logs remain under P60.
The P55 project and empty template were opened without saving. FITS, shared PNGs,
project assets and normal preferences were not rewritten.

The technical renderer manual's existing default/control paragraphs were corrected.
No installed extension, release ZIP or remote branch was updated. Velocity GPU
support remains a separate future assignment.

## Dialog refinement validation

The follow-up uses the same isolated Blender 5.2.1 / RTX 2060 / OpenGL setup.
The maintained return checks now decline with the actual "Continue with Eevee"
button. Enter still selects the recommended action on the right. Native mouse
checks cover both entry buttons, both return buttons, outside-click and Escape
persistence, the GPU-failure footer, and deferred callback cleanup.

| Check | Result |
| --- | --- |
| Native dialog choices and persistence | 10 passed |
| Return conditions, blockers, stale requests and simulated VR lifecycle | 39 passed |
| Existing GPU failure and confirmation suite | 19 passed |

Total for this follow-up: **68 assertions passed**. Receipts:
[dialogs](renderer-dialog-evidence/dialogs.json),
[returns](renderer-dialog-evidence/returns.json),
[GPU failures](renderer-dialog-evidence/confirmation.json).
Logs: [dialogs](renderer-dialog-evidence/dialogs.log),
[returns](renderer-dialog-evidence/returns.log),
[GPU failures](renderer-dialog-evidence/confirmation.log).
Sources are P60 `dialogs-r12`, `returns-r4` and `confirmation-r3`.
The controller now also accepts `-Check dialogs`.

Inspected screenshots:
[entry](renderer-dialog-evidence/switch-eevee.png),
[return](renderer-dialog-evidence/restore-gpu.png),
[return after an outside click](renderer-dialog-evidence/restore-after-outside.png),
[GPU failure](renderer-dialog-evidence/fallback-eevee.png).
Native dismissal is handled by re-presenting the offer, so its position can move
towards the pointer after an outside click. No renderer or supported-setting
change occurs from that click. The remaining limitation is this native popup
positioning behaviour. No headset or real XR server was used. Scientific shader
calculations were unchanged.

## Cosmetic follow-up

`encoding_controls.py` now supplies the four requested action-specific tooltips
through the choice operator's `description` callback. Its internal class
docstring is no longer the button tooltip. The shared footer uses the native
layout directly, retaining the green action style for entry, return and failure
dialogs. The right-hand recommended action remains brighter.

The 10 native dialog checks passed again under P60 `dialogs-r13`:
[receipt](renderer-dialog-evidence/cosmetics.json),
[log](renderer-dialog-evidence/cosmetics.log).
The [return dialog](renderer-dialog-evidence/cosmetic-return.png) was inspected
for both green shades and the brighter "Restore Direct GPU" action. Tooltip
wording was reviewed in the description callback. Native hover captures did not
show tooltip text during event simulation.
