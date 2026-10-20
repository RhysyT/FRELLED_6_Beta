# Stage 15 — advanced cameras and turntable animation

Implemented locally on 20 October 2026. Awaiting Rhys's normal-viewer review.
The authoritative implementation is `viewer/camera_animation.py`, sharing
the viewport capture state in `viewer/figure_export.py`.

## Controls and ownership

The former **Save image** panel is **Figure setup**. **Image edit** still creates
or reopens one region-owned camera, including WholeCube regions. The initially
closed **Advanced camera/animation control** panel has no Cube/Region or Enable
control. Selecting a revealed camera also exposes its controls.

Altitude and azimuth are degrees. Altitude is above Blender's XY plane.
Azimuth zero places the camera on the negative Y side, looking along positive Y.
Positive azimuth turns towards positive X. The second column shows target X/Y/Z
in world Blender coordinates. Internally it is an offset from the region centre,
so the target follows subsequent region movement. Distance is from this target.
The managed camera stays upright, including at either altitude pole.

Existing cameras are adopted without moving. Their viewing direction intersects
the plane through the region centre normal to that direction, preserving earlier
Auto offsets. Native edits are reflected while rotation is off. Changing a
managed orbit control establishes the upright orbit. Parenting, constraints,
deliberate roll and lens shifts are outside the tested managed-orbit workflow.

Both modes retain independent FOVs. Orthographic FOV keeps its Stage 14 meaning
and zero behaviour. Perspective starts at 50 degrees, shown as **FOV (°)**.
Perspective Auto recentres the visible region/axes/colour-bar footprint and
chooses an angular FOV to fit it. If necessary it backs away to bring the
footprint in front of the camera. Annotations remain excluded.

## Frames and recording

**Frames/turn** defaults to zero. Positive N gives displayed azimuth
`base + 360*(frame-1)/N`, modulo 360 degrees. Frame 1 uses the chosen base angle.
Frame N+1 repeats it, so frames 1–N make a seamless turn without duplicating the
endpoint. Recording from a later Start preserves this phase. Start and End are
inclusive recording limits, independent of timeline playback limits.

Rotation disables altitude, azimuth, target, distance and Auto controls, locks
native location/rotation/scale, and reapplies the frame-determined transform.
Returning Frames/turn to zero retains the current angle and restores prior
native transform locks. A persistent frame handler works without the runtime
timer.

The folder button opens Blender's native browser with MP4/H.264, PNG sequence
and JPEG sequence choices. The first destination is the project's **Movies**
folder, created if needed. Later openings retain the chosen path. Choose a
project folder in Files first if none exists. New projects and FRELLED saves
create Movies. Save As/Save Copy preserve Movies and rebase camera output paths.
Save Copy restores the live source path afterwards.

MP4 uses MPEG-4/H.264, Perceptually Lossless quality, Slowest encoding and no
audio through Blender's installed FFmpeg. It uses the specified filename.
Dimensions must be even, checked before recording. Default playback is
24 frames/s, adjustable in the panel. PNG/JPEG append `_0001`, etc., using actual
frame numbers. The normal button asks before replacing existing output in the
requested range. Invalid ranges and unfinished view preparation are rejected.

Recording uses native viewport animation with the same Material Preview,
dimensions, antialiasing, Clip FITS and Hide others behaviour as still images.
All available FITS projections receive temporary clipping, allowing projection
changes during a turn. Frame, range, output/encoding, viewport state, selection
and FITS projection are restored, including exceptions. Blender 5.2 requires
`image_settings.media_type = 'VIDEO'` before selecting FFmpeg. The shared still
path also restores this setting, including when native video output was selected.

Recording is synchronous, like existing image/analysis operations. There is no
separate background queue or custom cancel/progress interface. Interrupted work
may leave completed outputs. Long recordings, large output and cancellation
during encoding have not been benchmarked or independently verified.

## Clipping decision and experiment

Keep bounded automatic clipping. Near is half the nearest region-bound depth,
limited to 0.0001–0.1 Blender units. Inside the region it is therefore 0.0001.
Far follows the deepest region bound plus twice the longest region dimension,
with a minimum separation from near. Camera distance updates this immediately.

Blender 5.2.1 clamps requested zero near to approximately 0.000001.
A far limit of 1,000,000,000,000 produced major orthographic errors inside the
volume, including loss of visible FITS planes in one direction, even with near
set to 0.1. This effectively unlimited range is rejected.

The GPU fixture uses 16 sampled M33 planes per projection through the maintained
material/geometry builder, with a diagnostic positive signal floor to distinguish
empty sightlines from rendering failures. Supplied FITS files are unchanged.
Both camera modes were checked at azimuths 15, 45 and 95 degrees, 0.01 units
from the region centre inside the volume. Near values were 0.1, 0.01, 0.001,
0.0001, 0.000001 and requested zero, with bounded and extreme far limits.

At near 0.0001, bounded images differed from the 0.1 reference by less than 0.2
on average per 8-bit channel. The extreme far limit changed orthographic images
by over 20 on average in all three directions. These are static comparisons
across angles, not a measurement of interactive flickering on every GPU or scale.

## Verification

- `tools/check_stage15_camera_animation.py`: 30 assertions passed. Orbit geometry,
  aiming, region movement, separate FOVs, six Auto cases, frame phase/wrapping,
  locks, inside/distant clipping, Movies, Save Copy, reopen and re-registration.
- `tools/review_stage15_camera_animation.py`: 17 assertions passed in an isolated
  Blender configuration with preference autosaving disabled. Real PNG/JPEG
  sequences and MP4 for frames 3–6. Blender decoded four 320×240 movie frames.
  The first PNG agrees with a still at frame 3. Projection/clipping changes,
  state restoration, deliberately injected failure, still export from video
  mode, clipping comparisons and native format/destination browser are checked.
- Original Stage 14 integration and GUI regressions: 18 and 21 assertions passed,
  covering PNG/JPEG/raster EPS, dimensions, deletion/Undo/Redo, recovery and browser.

The affected panels, browser, recorded-frame images and clipping comparisons were
visually inspected. The GUI log includes an intentional recording-failure traceback.
Help remains a PLACEHOLDER. No broad science, full-size performance, network or
provider suites were rerun.

Selected results, logs and images: [docs/figures-stage15](../../docs/figures-stage15/).
Other outputs use `viewer/work_paths.py` under an isolated `FRELLED_WORK_DIR`.
The native operation is documented in Blender's
[Render Operators API](https://docs.blender.org/api/main/bpy.ops.render.html).
Encoder options and media-type behaviour were checked in installed Blender 5.2.1.
