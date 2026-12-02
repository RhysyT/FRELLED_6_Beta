# Occlusion cost and ordinary launcher startup

2 December 2026. Rhys reports that the revised occlusion appears correct. Production
code remains unchanged, awaiting his GUI instructions. Rhys has deprioritised
further launcher investigation. No additional GPU run was performed after his stop.

## Occlusion performance

[Raw timings](followup/timings.json) were measured in the existing P51 demo on the
NVIDIA GeForce RTX 2060, Blender 5.2.1/OpenGL, driver 576.88. The standalone script
is [measure_projection_occlusion.py](../../tools/measure_projection_occlusion.py).
P52 retains the full log and disposable output. No blend or viewer code was changed.

Twelve paired on/off trials alternated order after three warmup pairs per case.
A one-pixel framebuffer readback synchronised each measurement without copying
the whole image. Timings include the projection, depth pass when enabled and that
synchronisation. They exclude native scene drawing and final composition, so they
are not whole-viewport frame times or FPS. Thirty-six timing records cover all six
modes in sky/oblique views at 512 × 384 and 1024 × 768. Additional representative
cases put all reference objects behind the cube or hide them, separating the depth
overhead from the benefit of shorter rays.

For Maximum with the reference objects in their usual positions:

| Target | Occlusion off | Occlusion on | Typical added time |
| --- | --- | --- | --- |
| 512 × 384 | 0.70–0.75 ms | 0.93–1.00 ms | about 0.24–0.25 ms |
| 1024 × 768 | 1.34–1.58 ms | 1.77–1.99 ms | about 0.38–0.44 ms |

The paired differences and differences between separate medians need not agree
exactly. These figures support an added cost of roughly 0.2–0.4 ms in this small
scene, around 25–35% of its very fast Maximum projection stage. They do not imply
that total interactive FPS falls by that percentage.

The synchronised cached depth pass alone took about 0.4–0.5 ms, including its own
readback. Clearing/rebuilding its mesh batches took about 19 ms for these simple
reference objects. Ordinary view rotation reuses those batches. Adding or editing
geometry can incur the rebuild cost. More complicated opaque geometry can cost
more. The empty-scene Maximum comparison added about 0.08–0.09 ms at 512 × 384.
Median remained much more expensive overall, and its paired added cost ranged
from about 0.05 to 0.72 ms across the tested targets/views.

The first sky/Accumulation case showed a startup/clocking outlier and is not used
for the conclusions above. A proposed warmed repeat was not run after permission
was declined. The raw first-run values remain available, rather than being silently
replaced. This is a bounded cost estimate on M33, not a settled large-cube or Linux
benchmark. From the implementation, the extra depth work depends mainly on mesh
complexity and viewport size. Opaque surfaces can also save projection work by
shortening rays, but no larger FITS cube was tested.

## Ordinary launcher startup

Rhys clarified that the ordinary launcher opens the empty FRELLED configuration.
This was reproduced using an isolated copy of the installed extension, with an
independent observer add-on and no extra user command arguments. The extension's
startup callback opens its layout for a scene without `frelled_viewer`, replacing
the projection demo. The earlier isolated test did not have this extension enabled.

[projection_session.py](../../tools/projection_session.py) now runs before the
blend argument. It disables only the recognised FRELLED extension for this process,
with preference autosaving disabled before and after teardown. Other preferences
and add-ons are retained. The companion script is copied beside the demo. The P51
command file was updated without rebuilding or modifying the blend itself. The
builder supplies the same helper and argument order for future copies.

The isolated no-extra-arguments control opens the empty FRELLED layout. The corrected
case retains the requested M33 file throughout the observation, with FRELLED absent
only from that session's enabled list. A second case without FRELLED enabled also
retains M33. Another add-on and a custom tooltip preference are preserved. The saved
enabled-extension preference file remains byte-identical. Hashes of the normal
preference file and installed extension entry files also remain unchanged.

[Control](followup/control.json), [corrected enabled-extension case](followup/fixed.json),
[case without FRELLED](followup/clean.json), [preservation summary](followup/preservation.json).
The test profile/observer builder is [check_projection_launcher.py](../../tools/check_projection_launcher.py).
P53 holds the disposable profile, extension copy and screenshots. Production code
and the P50 original demonstration were not changed.
