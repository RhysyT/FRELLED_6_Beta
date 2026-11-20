# M33 transfer-lookup prototype

Follow-up: [Gallifrey's lookup result and the completed narrow-range check](LOOKUP_GALLIFREY_RESULT.md)
support production integration. The earlier boundary explanation below is
corrected by the independent reference calculation.

20 November 2026. Rhys approved improving Eevee first, using the limited beta
to uncover real-world issues, and deferring the direct GPU renderer. This
prototype follows the [measured shader penalty](GALLIFREY_SHADER_RESULT.md).
It does not modify the production renderer or release package.

## Gallifrey comparison

The transfer package is `../Beta Release Testing/Packages/FRELLED_M33_Lookup_r1.zip`.
After extraction, open `M33_Lookup_Probe.blend` in Blender 5.2.1 and use the
triangle **Run Script** button above `START_PROBE.py`. The **Probe** sidebar
offers **F**, the production appearance graph, and **L**, the lookup shader.
Both are Eevee methods. There is no direct GPU method in this comparison.

The initial display is L/XY with full logarithmic greyscale and opacity 0.1.
Pixel size and Eevee samples are fixed at 1. The first useful test is ZY
(300 planes), F/L/F at the same view, after compilation settles. Small rotations
at moderate zoom are enough. A lighter XY comparison is optional. The opacity
slider and a couple of colour/range presets provide the second useful check:
does L remain responsive when display settings change, and do F/L look alike?
There is no need to repeat a full projection/settings matrix.

The shared note is copied into each short sample when recording starts.
**Save report** retains all samples/notes, current display configuration and
table-update CPU measurements. Existing files are refused. The current table
calculation time is also shown in the panel. That excludes deferred GPU upload
and final presentation. Manual slider responsiveness remains important.

The complete README accompanies the package. Brief comparisons and cooling
pauses suffice for Gallifrey. **Pause drawing** hides the stack and cancels a
short sample. No deep zoom, automatic full sweep or prolonged stress is needed.

Optional Gallifrey launch from the extracted folder:

```bash
/home/rhys/Programs/blender-5.2.1-linux-x64/blender --factory-startup --disable-autoexec M33_Lookup_Probe.blend --python m33_lookup_probe.py
```

## Implementation and scope

L enumerates all 65,536 possible PNG16 scalar values into a 256 by 256
four-channel float32 image, with a 1 MiB CPU payload and full texture precision
requested. RGB is the transferred scene-linear colour and alpha is the final
opacity including zero masking and the cutoff. Nearest addressing reconstructs
the scalar index and explicitly samples texel centres. The shader has 17 nodes
versus the reference group's 199 nodes. Node counts are not GPU instruction counts.

The table is calculated after display settings change, not during navigation,
method/projection changes or ordinary redraws. It uses the authoritative
`transfer.remap` function for scalar decoding and remapping, followed by the
same brightness/contrast, tint, palette selection and opacity rules. Palette
tables are built by authoritative `palettes.table` and packed in the blend.
The reference graph is configured with the same values through frozen copies of
the authoritative transfer helpers. The full source graph remains available as F.

Eight display presets cover neutral greyscale, linear display of the log-encoded
data, reversed ranges, independent colour/opacity ranges, brightness/contrast,
opacity cutoff, Viridis and tinted Hot. Opacity is adjustable live. These are
controlled presets, not a complete replacement for FRELLED's controls. M33's
stored scalar encoding remains logarithmic 0.001 to 1. Only the chosen
80/270/300-plane projection is drawn, with full slice count and both-side ordering.

The prototype is limited to single-component PNG16 display. Floating-point
images, velocity colouring, independent colour components, multiple volumes,
opaque 2D display, save/reopen upgrades, axes/clipping and export integration
are not implemented here. The original scientific FITS and earlier probes remain
unchanged. Future production integration should retain the full graph for cases
whose lookup route is not validated.

All images and graph resources are packed. The controller and frozen helpers
are embedded verbatim and also supplied as files where needed. No embedded
automatic-execution flags are enabled, and no viewer registration is imported.
Opening another blend removes the UI, properties, timer and drawing handler.
Normal user preferences are not saved. Disposable output uses `viewer.work_paths`
under `../Beta Release Testing/ML1/`, with normal paths below 240 characters.

Authoritative experimental sources are:

- [Table calculation](../../../tools/probe_lookup_transfer.py)
- [Probe controller](../../../tools/m33_lookup_probe.py)
- [Builder](../../../tools/build_m33_lookup_probe.py)
- [Full-domain numerical checker](../../../tools/check_lookup_domain.py)
- [Viewport and update checker](../../../tools/check_m33_lookup_probe.py)
- [Completed-capture cost checker](../../../tools/check_lookup_capture_cost.py)

## Numerical checks

The domain checker renders every PNG16 scalar through both actual Blender node
graphs, exposing RGB and alpha separately as emission. A 512 by 512 image holds
four 256 by 256 fields: F RGB/alpha and L RGB/alpha. There is no volume blending
to hide individual scalar differences. Scene-linear 32-bit EXR data is read back
numerically. This is a scalar ramp, not a generated scientific image cube.

The [numerical audit](evidence/lookup-r1/domain.json) covers fifteen configurations:
the eight presets plus opacity 0/1, negative
brightness with unchanged transparency, zero contrast, collapsed ranges, a very
narrow logarithmic range and linear input encoding. Maximum absolute RGB and
alpha differences remain within the declared 0.0005 tolerance on a 0--1 scale.
The full results retain maximum/mean errors and counts rather than claiming
bitwise equivalence. Rendered values also reflect Eevee's intermediate precision.

The additional narrow-log-range case has one scalar where F returns a small
positive alpha and L returns zero, with maximum difference about 0.000149.
At the tested opacity of 0.1, the delivered presets have no zero-alpha-mask
disagreements. The later independent check establishes that L's zero at the
flagged lower boundary is correct. This paragraph originally reversed the
direction of the discrepancy. The correction and wider narrow-range evidence
are retained in the follow-up above. Arbitrary production display settings still
need integration coverage.

An independent sentinel table stores the low/high scalar-index bytes in separate
colour channels. Readback reconstructs all 65,536 indices with zero mismatches.
The PNG8 subset also reconstructs all 256 distinct values correctly. This proves
the addressing mechanism at the tested precision, not full PNG8 viewer integration.

## Viewport and update checks

The final `ML1/build4` [GUI audit](evidence/lookup-r1/audit.json) passed **134
checks**, covering 26 drawing cases, 13 F/L image comparisons, active shader and
projection checks, all eight presets, both sides of all three projections,
four F/L/F/L short samples, ten live opacity updates, report/notes export, pause
and cleanup on loading another blend. The maximum whole-image mean absolute
F/L difference was about 1.75e-7 on the 0--1 channel scale. The
[startup](evidence/lookup-r1/startup.png), [controls](evidence/lookup-r1/controls.png),
[neutral F](evidence/lookup-r1/300_1_F_neutral.png)/[L](evidence/lookup-r1/300_1_L_neutral.png)
and [Viridis F](evidence/lookup-r1/300_1_F_viridis.png)/[L](evidence/lookup-r1/300_1_L_viridis.png)
images were visually inspected. The same final candidate passed the numerical
and sentinel tests above in a separate background process.

On the development RTX 2060/OpenGL machine, median CPU times across ten opacity
updates were 5.48 ms for table calculation, 0.15 ms for assigning/updating the
lookup image and 1.29 ms for reference configuration (6.91 ms total). Measured
request-to-drawing-callback times ranged from 39 to 55 ms, with a 44 ms median.
They include deferred GPU work and event scheduling, and exclude final
presentation. A preceding focused run gave shorter 24--29 ms steady values.
Neither run establishes mouse-drag responsiveness on Gallifrey.

Ordinary-view drawing measurements were variable. The final F/L/F/L short
callback medians were 41.7/13.8/41.2/39.1 ms. Blocking native viewport captures
at the same initial oblique view gave 65.5/74.1/72.0/65.6 ms, providing no
consistent local improvement under that capture protocol. A second bounded
face-on test, distance 350 at the same 300-plane workload, gave
82.0/70.1/78.6/71.6 ms: about 12% shorter on average with L. Both protocols
retain capture or scheduling overhead and are not interactive FPS. The
[oblique](evidence/lookup-r1/capture-oblique.json) and
[face-on](evidence/lookup-r1/capture-faceon.json) records preserve every retained
sample and warm-up. Gallifrey performance remains unmeasured for this candidate.

The [build record](evidence/lookup-r1/build.json) retains the input-fixture hash,
table size, preset list and source hashes. The
[delivery receipt](evidence/lookup-r1/delivery.json) records the 21,096,759-byte
ZIP, its eight-member enclosing folder and verified actual extraction. The
packaged controller bytes match the tested external source. No test-owned
Blender process remained after completion.

During development, palette-state transitions required guarded palette writes
and additional redraws to settle compilation. Avoiding redundant viewport and
visibility writes reduced update overhead, but exposed a reference-image issue
when switching between graphs with different UV attributes. GPU readback showed
the parameter texture itself was correct. Refreshing mesh batches only when the
connected shader changes restored correct images. This is a new diagnostic
switching issue, not a reported production FRELLED defect. Earlier builds and
failed checks remain preserved under ML1.

Both methods update the table and reference controls when settings change so
their display stays matched. F's slider timings in this probe therefore include
the experimental table work, and are not a clean production-slider baseline.
Navigation samples do not recalculate the table. Request-to-callback timing
includes scheduling and a synchronous readback, while excluding final viewport
composition/presentation. Completed native viewport captures provide a second
bounded measure with capture overhead. Neither protocol is interactive FPS.

## Next action

Rhys's Gallifrey F/L comparison is positive, and the identified narrow boundary
has been checked independently. Integration remains a separate task: extend or
retain fallbacks for other display
features and encodings, integrate resource ownership and persistence, and check
the real viewer's figures/animation/clipping and loading lifecycle. A full
direct-GPU renderer remains deferred in favour of a functional limited beta.
