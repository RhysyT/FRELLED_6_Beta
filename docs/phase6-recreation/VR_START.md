# Human-scale VR starting view — 13 November 2026

**Headset follow-up:** Rhys confirms the improved scale but reports an odd
orientation. [The orientation correction](VR_ORIENTATION.md) fixes premature
alignment against Blender's placeholder pose and passes 86 focused assertions.
Its physical headset outcome remains unconfirmed. Further VR development and
performance work are deferred to post-release.

Rhys confirms that the server starts and displays his data in a headset. His
further test found an unusable initial scale and position: an initially white
view, apparently inside the axes, and a cube hundreds of metres or more tall.
Camera startup was better but did not resemble the monitor view closely enough.
He requested a longest dimension of about one metre, a free-view starting point
one metre beyond the cube, and sensible camera-relative startup.

## Implementation

`viewer/vr_view.py` computes a fitted eye pose and configures Blender's XR viewer.
It does not resize/translate scene geometry, move a camera, change scientific
coordinates or change the scene's unit settings.

- Display bounds use the cube grid with current spectral stretch, together with
  visible loaded particle bounds. Axes-only and empty-viewer fallbacks are supported.
  Multiple aligned cubes share the same grid. Text outside the grid is not
  included as a separate model dimension.
- The longest displayed dimension becomes **one metre** through XR scale.
  Blender 5.2 combines navigation scale, View Scale and scene unit scale. The
  startup settings compensate the latter two factors without modifying scene
  units. A minimum extent of `1e-6` avoids a zero-scale degenerate point.
- A free-view start follows the launching viewport's horizontal bearing, faces
  the data centre and uses the centre's height. The **nearest point of the data
  bounding box is one metre away**, including diagonal approaches. A top/bottom
  desktop view falls back to a horizontal approach.
- When the launching viewport is in camera view, the evaluated camera position
  supplies the bearing and elevation. A useful camera position is retained.
  Inside/near cameras are pushed out to one metre from the bounds. Very distant
  cameras are brought within three metres. The view faces the data centre so
  an off-centre camera does not start with the data behind the user. Camera lens,
  shift, roll and the desktop frame are not reproduced exactly in the headset.
- The first tracked XR eye pose receives a **one-time** navigation adjustment.
  This compensates initial headset rotation and supports camera elevation/pitch,
  which native base-pose heading alone cannot reproduce. Subsequent head motion
  and native controller navigation remain free. Pending alignment is cleared on
  stop, file loading and unregister, with a bounded 20-second startup deadline.
- Positional tracking is enabled and absolute tracking is disabled so the initial
  room-origin offset is removed. Initial clipping is 5 mm to 100 metres in XR view.
  Existing action-map/controller choices are retained.

An owned “FRELLED fitted view” custom landmark is reused on subsequent starts,
leaving existing user landmarks intact. Each new start recalculates from the
current data/stretch and launching view. Native landmark and View Scale controls
remain available after startup.

`recreation.py` replaces only the Session section's start/stop action with
`frelled.vr_session`. The root “Start VR server” popup and its other sections
remain. The popup states “Longest data dimension: 1 metre”. Ordinary Blender's
native VR panels/operators are not patched. Rhys's existing help is unchanged.

Blender's [XR settings API](https://docs.blender.org/api/5.0/bpy.types.XrSessionSettings.html)
describes the base pose/scale settings. Its
[XR session implementation](https://github.com/blender/blender/blob/main/source/blender/windowmanager/xr/intern/wm_xr_session.cc)
documents native heading-only camera bases, removal of initial tracked position,
and the scale composition. The installed Blender 5.2.1 RNA and bundled add-on
were inspected for the properties used here.

## Validation and limits

- **82 background assertions passed**, including all prior recreation/load/flight
  checks. New checks cover units 1/0.01/10, spectral stretch 0/1/30, one-metre scale
  and standoff, ordinary/inside/remote/above cameras, a rotated and offset tracked
  head pose, all box corners in front, unchanged scene geometry/camera/selection,
  preserved user landmarks, landmark reuse, startup failure, scheduling, first-pose
  handoff and cleanup. Matrix checks independently compose the base, tracking and
  navigation transforms. They do not execute the OpenXR renderer.
- **31 native GUI assertions passed**, including popup sections, normal/narrow
  layout, actual simulated flight input, cancellation, confirmation, save/reopen
  and lifecycle cleanup. The [Session popup](vr-fit/session.png) was inspected.
- [Background results](vr-fit/background-results.json),
  [assertions](vr-fit/background-checks.json), [pose values](vr-fit/poses.json),
  [GUI results](vr-fit/gui-results.json) and [GUI assertions](vr-fit/gui-checks.json)
  retain the focused evidence. The inventory audit and scoped whitespace checks
  passed. The full 176-entry profile was not repeated.

The first background attempt stopped at an over-broad preservation assertion:
it compared scene matrices across the fixture's deliberate stretch changes and
dependency-graph updates. The corrected assertion snapshots evaluated state
immediately before/after preparation. Final background run `20b2d46ab536` passed.
GUI evidence is from `23ccd6eb4db7`, whose background failure is retained separately.
An intermediate background pass `6be2ff73adec` preceded the final timer assertions.

Disposable outputs remain in `%TEMP%/FRELLED-vr-fit-20261113/Runs/<run ID>/`.
Checks used isolated settings, image repository and synthetic FITS inputs. No
headset/OpenXR session was started by these automated checks. The actual perceived
scale, first tracked-pose timing, both free/camera starts and controller adjustment
still need Rhys's headset retry. This is ready for that review, not confirmed
headset acceptance or a VR performance result. Phase 5 remains open.
