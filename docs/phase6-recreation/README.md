# Stage 30 complete — I Should Be Working — 9 November 2026

**13 November follow-up:** Rhys confirms headset display and the improved
[human-scale VR startup](VR_START.md), but reports incorrect orientation.
[The orientation follow-up](VR_ORIENTATION.md) records a startup-readiness
correction with focused checks. Its physical headset outcome is unconfirmed.
Further VR development and performance work are deferred to post-release.
The report below retains the original scope.

Rhys declared Stage 30 complete and feature development finished until
post-release. The Management tab's “I Should Be Working” panel, flight feature
and panel compaction are accepted. Remaining project work is cleanup,
documentation and release. Headset/session testing remains deferred until he
has his headset. Release readiness has not yet been established.

## VR

`viewer/recreation.py` enables Blender's bundled `viewport_vr_preview` add-on
for the viewer session. It does not save add-on preferences. The existing
panel filter suppresses its VR sidebar category in FRELLED scenes even with
“Standard Blender tools” enabled. Ordinary Blender scenes retain the native
panels. Unregister restores the filter and disables the add-on only if FRELLED
enabled it.

“Start VR server” opens a pop-up with a section selector. The Session and view,
Landmarks, Action maps, Viewport feedback and Location scouting sections call
the installed add-on's own draw methods. Header toggles remain separate from
native bodies which can disable themselves. Starting/stopping a session is the
native “Start VR Session”/“Stop VR Session” action. Hardware and OpenXR runtime
setup remain the user's responsibility. There are no new FRELLED VR analysis
tools. Neither headset display nor controller operation was tested.

## Flight

Rhys chose FRELLED flight controls after being told that Blender's native Fly
operator exposes no Python speed property. This is a separate modal operator,
not a change to native Fly or its keyboard shortcut. See the
[Blender Fly implementation](https://github.com/blender/blender/blob/main/source/blender/editors/space_view3d/view3d_navigate_fly.cc).

Mouse position outside a central dead zone steers. W/S select continuous
forward/backward cruise, A/D left/right and Q/E down/up in the view's axes.
Releasing a direction key retains cruise. Space stops translation. Main-keyboard
+/−, numpad +/− and the wheel change throttle by five percentage points.
Left click/Enter keep the final view. Escape/right click restore its initial
location, rotation, distance and perspective. Losing window focus also cancels.
The panel and flight HUD list the controls. No clickable Stop button is needed.

Throttle is saved per scene, from 0% to 100%. Speed in displayed Blender units
per second is `max(nx, ny, nz * spectral_stretch) / 5 * throttle / 50`.
Successful FITS commits reset to 50%, including previews and volume loads.
Mode-only switches do not reset it. Cancelled/failed loads preserve the setting.
Stretch changes affect speed immediately. Empty viewers use a unit-per-second
mid speed. The five-second crossing is the mathematical cruising speed, with
no acceleration ramp. Integration uses elapsed time and caps a single stalled
update at 0.1 seconds to avoid large jumps, so prolonged low frame rates can
lengthen the actual crossing time.

Flight creates a free perspective view and does not move camera objects or
change selection. Orthographic entry includes the viewing distance explicitly
because its view matrix omits that offset. Confirmation retains a useful orbit
pivot. Cancellation, file loading and unregister remove the timer, draw handler,
cursor and status text. Rhys supplied the help. An initial spelling/typo pass
was followed by his final replacement, committed as supplied with a plain URL
instead of the Markdown link. The closing code edit adds the final full stop
to the WASD instruction. No additional Blender checks were needed for that
punctuation/help-only closeout.
His requested compact instructions combine steering, direction keys, throttle,
stopping and exit/cancel into five rows at normal width. They wrap on narrow
sidebars. W/A/S/D labels retain the correct direction ordering.

Flight temporarily compacts the other FRELLED panel bodies to headers on both
sides of the launching viewport. “I Should Be Working” remains expanded.
The draw wrappers omit those bodies without changing Blender's saved expansion
flags. Right click/Escape, confirmation and cleanup restore the original bodies.
Other viewports/windows are unaffected. The helper is in `recreation.py`, with
the draw gate in `ui_style.py`.

## Validation

Bounded scripts: `tools/check_recreation.py` and `tools/review_recreation.py`.
Blender 5.2.1, isolated TEMP configuration, extensions, image repository,
management settings and test projects. Scientific inputs were small synthetic
FITS cubes. No supplied FITS, normal preferences, durable image repository or
existing projects were changed. No full suite or performance benchmark was run.

17 background checks and 31 native GUI checks passed. Retained summaries and
inspected native captures are in [evidence/](evidence/).
The checks cover successful/cancelled/failed loads, stretch-aware calibration,
scene independence, registration, native popup sections, normal/narrow layout,
actual simulated keyboard/mouse flight input, stopping/cancellation/confirmation,
camera and selection preservation, orthographic entry, load cleanup, saved
throttle and flight compaction/restoration. Follow-up normal (501 px), narrow
(301 px) and before/during/after-flight captures were inspected. Full headset
validation remains Rhys's next checkpoint.

The first GUI harness crashed because its audit callback had an unsupported
third parameter. A corrected two-argument callback ran the checks. Later harness
shutdown needed a deferred callback after reopening the saved test project,
rather than an unsupported quit-operator argument. The final run completed and
closed its own window. These were check-script corrections.
