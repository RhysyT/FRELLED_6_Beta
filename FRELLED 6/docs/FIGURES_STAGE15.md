# Stage 15 — advanced cameras and turntable animation

Implemented and accepted by Rhys on 20 October 2026 after the refinement pass
below and normal-viewer review. Rhys confirmed improved rendering times and
resolved clipping. Final Orthographic, Distance and Frames/turn tooltips use his
requested wording. `viewer/camera_animation.py` manages controls and Timeline,
`animation_recording.py` manages cancellable capture, and `animation_encode.py`
encodes movies using the existing Blender binary. Capture state is shared with
`viewer/figure_export.py`.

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
inclusive recording limits. With rotation enabled, the Timeline shows one turn
with 10% padding at each end. In 2D its available range covers the longer of the
rotation period and the largest imported projection's slice count. Beyond the
active projection's last image, that image is retained while rotation continues.
Changing projection retains the rotation frame. Disabling rotation restores
the usual active-projection slice limits, or the preceding 3D playback range.

Rotation disables altitude, azimuth, target and Auto controls, locks
native location/rotation/scale, and reapplies the frame-determined transform.
Distance remains adjustable without changing the rotation phase or axis.
Returning Frames/turn to zero retains the current angle and restores prior
native transform locks. A persistent frame handler works without the runtime
timer.

The folder button opens Blender's native browser with MP4/H.264, PNG sequence
and JPEG sequence choices. The same-row **Movie location** field displays the
default project's **Movies** path before a destination has been chosen. The browser
creates that folder if needed. Later openings retain the chosen path. Choose a
project folder in Files first if none exists. New projects and FRELLED saves
create Movies. Save As/Save Copy preserve Movies and rebase camera output paths.
Save Copy restores the live source path afterwards.

MP4 uses MPEG-4/H.264, Perceptually Lossless quality, Slowest encoding and no
audio through Blender's installed FFmpeg. It uses the specified filename.
Dimensions must be even, checked before recording. Default playback is
24 frames/s, adjustable in the panel. PNG/JPEG append `_0001`, etc., using actual
frame numbers. The normal button asks before replacing existing output in the
requested range. Invalid ranges and unfinished view preparation are rejected.

Recording captures native viewport frames in Material Preview with the chosen
dimensions, Clip FITS and Hide others behaviour. Animations use the finite
viewport sample count, or 16 when the viewer's value is zero (unlimited).
Still figures retain at least 64 samples. This removes the previous forced
64-sample cost from every animation frame.
All available FITS projections receive temporary clipping, allowing projection
changes during a turn. Frame, range, output/encoding, viewport state, selection
and FITS projection are restored, including exceptions. Blender 5.2 requires
`image_settings.media_type = 'VIDEO'` before selecting FFmpeg. The shared still
path also restores this setting, including when native video output was selected.

The application timer captures one frame at a time, returning to the interface
between frames. **Cancel** appears only during recording, at the bottom of the
panel. Other FRELLED controls use the shared busy state. Capture cancellation
retains completed sequence frames and restores the viewer. Movie recording first
captures temporary PNG frames, then runs a hidden, factory-startup Blender process
using its native sequence editor/FFmpeg encoder. No new dependencies are installed.
Cancel also terminates this owned encoder. An existing movie is replaced only
after successful encoding, so cancellation preserves it. The job's temporary
frames are removed on completion, cancellation or failure. Movies therefore
temporarily require disk space for an image sequence. Saving or changing the
project folder is blocked until recording finishes or is cancelled.

The panel's explanatory sentence was removed. Help is in its header. The console
now reports measured setup time and, for every frame, preparation, drawing,
writing and total wall time. Encoding/startup and overall elapsed time are separate.
Blender's normal log prefixes are timestamps since startup, not frame-save times
([logger implementation](https://github.com/blender/blender/blob/main/intern/clog/clog.cc#L457)).

## Clipping decision and experiment

Keep bounded automatic clipping, with substantially more padding. With Clip FITS
enabled the region supplies the data bounds. Otherwise the whole displayed cube
and any transformed stacks supply them. Visible main axes and region-owned
components, including labels, contribute too. Near is limited to 0.0001–0.01
Blender units and includes padding before the closest bound. Far includes several
times the overall extent and a margin based on camera distance. Distance updates
the bounds immediately, including during rotation.

Blender 5.2.1 clamps requested zero near to approximately 0.000001.
A far limit of 1,000,000,000,000 produced major orthographic errors inside the
volume, including loss of visible FITS planes in one direction, even with near
set to 0.1. This effectively unlimited range is rejected.

The original clipping experiment used 16 sampled M33 planes per projection through the maintained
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

Refinement checks also passed:

- `tools/check_stage15_refinements.py`: 18 assertions covering 2D/3D Timeline
  ranges and restoration, held slices, retained frame on projection changes,
  adjustable Distance during rotation, default destination and padded cube/label bounds.
- `tools/review_stage15_refinements.py`: 27 assertions using **all 650 planes** of
  M33 at 1000×800. Actual timer-driven capture cancellation and encoder termination,
  existing-movie preservation, output/state restoration, both clipping choices,
  MP4 dimensions/frame count/colour comparison, and visible Timeline padding.
- `tools/review_stage15_timeline.py`: nine native Timeline assertions covering
  rotation longer than slice coverage and vice versa, view padding, frame holding,
  disabling rotation and restoring the original 3D range.

The full M33 profiler (`tools/profile_stage15_render.py`) measured warmed native
drawing around 0.415 s/frame at 64 samples versus 0.147 s at 16 samples. PNG writes
were around 0.06 s. The final timer-driven 1000×800 tests typically captured frames
in about 0.2 s including preparation/drawing/writing after setup. Setup, shader
compilation, interface scheduling and movie encoding add time separately.
This is a bounded local measurement, not a performance guarantee for other scenes
or hardware. The diagnostic M33 signal floor is retained in these tests.
Long production recordings remain unbenchmarked.

The affected panels, browser, recorded-frame images and clipping comparisons were
visually inspected. The GUI log includes an intentional recording-failure traceback.
Help remains a PLACEHOLDER. No broad science, full-size performance, network or
provider suites were rerun.

Selected results, logs and images: [docs/figures-stage15](../../docs/figures-stage15/).
Refinement results: [refinements](../../docs/figures-stage15/refinements/).
Other outputs use `viewer/work_paths.py` under an isolated `FRELLED_WORK_DIR`.
The native operation is documented in Blender's
[Render Operators API](https://docs.blender.org/api/main/bpy.ops.render.html).
Encoder options and media-type behaviour were checked in installed Blender 5.2.1.
