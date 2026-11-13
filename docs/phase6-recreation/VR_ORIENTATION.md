# VR orientation follow-up — 13 November 2026

Rhys confirms the [one-metre startup scale](VR_START.md) is a substantial
improvement. The data still appears below and slightly behind him, with little
difference between camera/free starts. He also reports jank in the empty SteamVR
environment and a PC VR game failing to enter VR mode. Those observations are
not diagnosed as FRELLED performance defects. He requests only the orientation
correction now, with further VR work/performance investigation deferred until
post-release. VR is not intended for serious analysis at this stage.

## Identified startup defect

The earlier `finish_start` used `viewer_scale > 0` as proof of a tracked frame.
Blender's
[viewer-scale getter and navigation initialization](https://github.com/blender/blender/blob/main/source/blender/windowmanager/xr/intern/wm_xr_session.cc#L815)
can return/initialize that scale to **1 before valid view data exists**. Its
[pose getters](https://github.com/blender/blender/blob/main/source/blender/windowmanager/xr/intern/wm_xr_session.cc#L464)
return zero position and identity rotation in that state. Python RNA does not
expose the native `is_view_data_set` flag. The installed 5.2.1 RNA was inspected.

Consequently the old code could apply the one-time alignment to placeholder
values, then stop waiting before the first real pose. That can add the intended
rotation/translation on top of the subsequently available native base pose,
giving a displaced/tilted view. This is a confirmed bug in the previous FRELLED
startup change and a plausible explanation of the headset observation. The
headset-specific outcome is not established by the synthetic reproduction.

`pose_ready` now requires finite pose data and a valid rotation, and ignores
Blender's exact zero-position/identity-rotation fallback even when scale is
positive. Only then is alignment applied. A real rotated pose at the world origin
is allowed. A valid identity pose exactly at the origin is indistinguishable from
the native fallback through this API and will retain the bounded waiting behavior.
The fitted FITS-cube eye is outside its origin-based bounds, so its intended
startup position is not that origin/corner. A timeout retains the fitted native
base pose without applying placeholder navigation.

The one-metre scale, camera placement, geometry and FITS-to-Blender Y/Z mapping
were not changed. The latter already matches the displayed scene geometry.

## Checks and evidence

- [Reproduction](vr-orientation/reproduction-results.json): run `89d345240cea`
  fails against the previous code at “Positive XR scale with an uninitialized
  pose keeps waiting”. [Failure log](vr-orientation/reproduction.log).
- [Passing focused run](vr-orientation/results.json): `fd76a72dd064`, **86
  assertions**, retaining previous scale, standoff, camera/headset matrix,
  preservation, flight and lifecycle coverage. [Assertions](vr-orientation/checks.json).
- New coverage checks the positive-scale placeholder, unchanged navigation while
  waiting, a valid rotated origin pose, alignment from the actual composed
  base/headset transform, exactly-once completion and bounded no-pose timeout.
- [Source hashes](vr-orientation/source-hashes.json) identify the checked files.
  The inventory audit, source/report links and scoped whitespace checks passed.

Outputs are under `%TEMP%/FRELLED-vr-orientation-20261113/Runs/<run ID>/`, using
isolated settings/repositories and synthetic FITS. No actual headset, SteamVR
setting, performance benchmark or full regression profile was exercised. UI is
unchanged, so the preceding 31 native GUI assertions/capture were not repeated.

Rhys subsequently retried the correction and confirms: “The cube now appears
in a sensible location and at a sensible size.” This is his physical headset
confirmation, not an additional automated check. He considers VR sufficient for
the initial completion and has noted possible further VR tests after Phase 6
in his Roadmap. Further VR development/performance work is deferred. He will
start a new conversation to finish Phase 5, which is not yet declared complete.
