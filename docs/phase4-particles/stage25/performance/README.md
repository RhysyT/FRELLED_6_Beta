# Camera and particle update performance — 2 November 2026

Rhys subsequently identified excessive particle sizes/overlap as the GUI slowdown
and confirmed that reducing sizes restores responsiveness in both test projects.
No additional GUI fix is requested. Investigation used the supplied `Particle Animation
Test` project and its existing million-row `gas_200.fits` table. No original
blend, animation package, movie, source data or user preferences were saved or
changed. All generated recordings/configurations used `viewer/work_paths.py`
with a named temporary work root. Phase 4 acceptance remains outstanding.

## Causes and changes

`camera_animation.apply()` compared the requested camera matrix against Blender's
reconstructed matrix with an absolute tolerance of `1e-7`. Blender decomposes a
matrix assignment into float32 transform channels. In this project, reconstructing
the rotation differs by approximately `1.19e-7`, although the requested transform
has not changed. Every 50 ms UI poll therefore reassigned the matrix and tagged
the camera transform again, including outside camera view with the timeline
stopped. This unnecessarily invalidates the dependency graph and can disturb
viewport rendering while using the GUI. The tolerance is now `1e-6`. Actual
frame/control changes still move the camera.

`particle_runtime.appearance_stamp()` included the raw timeline frame. The static
table in this project therefore rebuilt one million positions, sizes, colours,
opacities and bounds on every turntable frame, then dirtied its GPU textures.
`Source.frame_number()` now resolves the actual source frame, including endpoint
holds and sequence gaps, before making the stamp. The callback still checks every
frame. Source motion, appearance changes and explicit particle animation time
still update the display. Unchanged static/held frames reuse their buffers.
GPU and native particles and associated vectors follow the same rule.

An additional bug was found during recording checks: the older **"Render camera
animation"** used Blender's viewport-render operator, which omits custom GPU
draws. Rhys explicitly authorised fixing this in the cleanup. Its recorder now
uses `particle_animation.capture()` when GPU particles are present, and releases
the temporary image after saving. Native-only scenes retain the preceding path.
This shares the existing native-scene depth/occlusion limitation of "Run
animation". Vector capture is outside this change.

## Measurements and limits

Blender 5.2.1, isolated 1400×1000 window, original saved Material Preview view.
These are short local measurements, not guaranteed interactive frame rates.
Retained [before](before.json), [after](after.json) and
[rotation round-trip evidence](rounding-before.json). `tools/profile_particle_camera.py`
profiles a supplied blend without saving it.

| Operation | Before | After |
| --- | ---: | ---: |
| Frame evaluation without redraw | 219 ms | 0.55 ms |
| Frame change + redraw outside camera | 262 ms | 41 ms |
| Frame change + redraw in camera | 261 ms | 61 ms |
| Frame change + redraw after leaving camera | 261 ms | 42 ms |
| Stationary camera transform tags in five polls | 5 | 0 |

Warm interface polling took about 1 ms both before and after. Stationary full
window redraws were roughly 35–53 ms across these tests. Entering/leaving camera
view alone did not reproduce severe persistent GUI lag. A full 250-frame
1000×1000 recording also did not reproduce it: outside-view redraw was about
39 ms before the fixes and 47 ms after, with polling still about 1 ms. The
comparison nevertheless established and removed the repeated camera invalidation.
Rhys's subsequent test identified oversized particles and extensive line-of-sight
overlap as the cause of the reported GUI symptoms. The camera/buffer changes above
remove independent unnecessary work, rather than establishing that camera polling
was responsible for the reported GUI lag.

The two full recordings in these profiles used the older recorder **before its
GPU capture fix**. Their output was black because that path omitted GPU particles.
Their recording durations are not evidence of GPU capture performance. Actual
GPU recording was subsequently validated with the small mixed-style fixture below.
The frame/redraw measurements above did draw the million-particle viewport.

## Validation

The maintained runner passed [five background entries](background-regressions.json):
the new camera/buffer check, particle animation, generated particle sequence,
Stage 20 N-body and Stage 20 refinements. The new check contains
[11 assertions](update-checks.json), including static GPU/native/vector buffer
reuse, opacity/RGB/size changes on every frame, multi-frame single files, sequence
gaps, independent particle animation time, stationary camera polling across a
complete turn, and real camera frame/control movement.

The final [camera/render run](render-regressions.json) passed three entries:
particle animation viewport, Stage 14 figure export prerequisite and Stage 15
camera animation. The expanded particle viewport check has
[58 assertions](viewport-checks.json). It includes actual "Run animation" output,
mixed M33 integration, the older recorder's GPU/SPH/native/column-multiplier output,
native-only fallback, temporary image cleanup, and restoration of frame, sampling,
camera view and overlays. Inspected the retained
[mixed-style turntable](turntable.png) and [native-only frame](native-only.png).
The first attempt at the expanded test failed because it retained a stale region
reference after startup rearranged the viewport. Reacquiring the current region
fixed the test, and the final run passed. The full suite was not run.

No other runtime bugs were changed. Unrelated existing working-tree edits were
left alone. Next: remaining Stage 25 animation review.

## Export versus live brightness investigation

Rhys reports brighter saved particles, especially at overlaps, and prefers the
saved appearance. No appearance change is requested or implemented. Both saved
test viewers use Standard colour management, no Look, exposure zero and gamma one.
They use sharp GPU particles and SPH respectively. Both display and capture use
the same particle shader. Capture uses an RGBA16F offscreen target, then a Linear
Rec.709 image and `save_render()`. The live callback draws into Blender's viewport
target. Blender documents separate scene/overlay colour buffers and their
[colour handling](https://developer.blender.org/docs/features/gpu/color_management/).

A disposable small GUI probe confirmed 8-bit quantisation in the live draw target
and floating-point storage for export. A single opaque grey particle agreed:
live RGB 124/255 and saved RGB 124/255. This argues against a blanket gamma/colour
conversion error for opaque particles. Limited precision during many transparent
blends is a plausible contributor to the reported brightness difference. Shader
overlap/opacity behaviour is shared, rather than extra particle lighting at export.
The probe reads the live draw target before final viewport compositing, so it does
not conclusively isolate the final displayed brightness difference in the two user
projects. Full matched final-window pixel comparisons were not performed.

Settings are another possible contributor. The saved PAT2 viewer has live size
multiplier 1 and opacity multiplier 0.1, while its prepared end display records
3 and 0.01. Merely selecting the same timeline frame does not apply prepared
appearance endpoints to the interactive viewer. The original Particle Animation
Test viewer's saved live size/opacity multipliers match its recorded end display.
Both user files were inspected read-only, with no saves. Probe scripts and output
remain disposable under `work/` and the named temporary work root respectively.
