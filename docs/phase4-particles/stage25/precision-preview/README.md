# Live floating-point particle preview — 2 November 2026

Rhys completed the trial and requested the maintained
["High precision" toggle](../high-precision/README.md). This report and launcher
retain the isolated investigation and its original measurements.

Investigation only, ready for Rhys to try before deciding about implementation.
No maintained viewer module, existing launcher, supplied FITS file, original
blend or animation package was changed. This is a separate script which installs
its draw callback and small panel only in the experiment's Blender process.
Normal viewer rendering remains unchanged.

## Try it

Run [Preview_particle_precision.cmd](../../../../Preview_particle_precision.cmd).
It opens the saved PAT2 project in a separate Blender session. To use another
saved project, drag its `.blend` onto the launcher, or provide the quoted path
as its command-line argument.

The **"Precision test"** tab contains **"Float particle buffer"**. The initial
state is off. Tick the checkbox or press **F8** with the pointer over the viewport
to alternate between normal and experimental drawing at the same view, frame,
particle size and opacity. Orbit, zoom and change particle appearance normally.
Closing this window ends the experiment. Saving is not needed.

The launcher uses the existing development Blender (or `FRELLED_BLENDER`), its
bundled Python and the session-only Blender 2.7 keymap. An existing isolated config
under the named temporary work root is used, or created with splash disabled.
Normal user preferences are neither loaded nor saved. The default work root is
`%TEMP%/FRELLED-particle-precision/`, accessed through `viewer/work_paths.py`.
Project startup is explicitly enabled for these trusted local viewers, without
changing a global auto-execution preference.

## What this experiment does

`tools/preview_particle_precision.py` draws the existing GPU particle shaders
into an **RGBA16F** colour texture, then composites the result into the normal
viewport. There is no particle shader change, CPU image readback, second Eevee
scene render or repeated buffer allocation during steady drawing. Buffers are
reused until the viewport size changes and cleared on loading another file.
The final display still has limited precision, but particle contributions are
accumulated in floating point before that final conversion.

Sharp particles retain alpha-over compositing. SPH retains additive compositing.
The two groups are drawn/composited separately so SPH light is not interpreted
as ordinary coverage. The same float colour/depth allocation is reused for both.
Approximate extra allocation is 12 bytes per viewport pixel (8 colour + about
4 depth), or about 24 MiB at 1920×1080. Float blending uses more memory bandwidth
than the existing 8-bit target. The cost depends on covered pixels and overlap,
not merely the particle count.

This uses the same colour precision as the particle export target, but does not
promise exact export matching. The normal Blender viewport/overlay compositing
pipeline remains in use. Both scene colour and overlay targets are documented in
[Blender's viewport pipeline](https://developer.blender.org/docs/features/gpu/viewports/color_management/).

## FITS and depth limitations

Normal FITS volume stacks are native meshes/materials drawn by Eevee into its
main scene-colour pipeline, which already uses floating-point scene colour.
They do not use this particle overlay callback and are not changed by this
experiment. FITS tables/images loaded **as particles** do use the particle path.
Native N-body points also retain their normal Eevee path. Vectors keep their
existing draw path.

The prototype has its own depth buffer. It preserves depth interactions between
GPU sharp particles and SPH, but **does not copy native-scene depth**. Native
objects/regions/axes may therefore overlap differently when the experiment is on.
It is intended for the particle-only test files, not for accepting mixed FITS
occlusion behaviour. A production option would require a separate depth/compositing
design and broader verification. No FITS coexistence or scientific parity is claimed.

## Observed appearance and cost

All comparisons use the original million-particle `gas_200.fits` source, the same
view and settings within each A/B pair, and Blender 5.2.1. Sharp-particle runs use
a 1400×1000 window. The final PAT2 launcher check uses its saved maximised
1920×1000 window, so the timings between those projects are not directly comparable.
The smaller-radii run changes the radius multiplier from 10 to 1 in memory only.
All benchmarks use the actual final-window redraw and screenshots, not a read
of the uncomposited overlay buffer. Twenty measured redraws follow three warmups
in each of four alternating normal/float batches. Ranges below are the two batch
medians, rounded. These are short forced-redraw measurements, not guarantees of
orbit/playback performance on other hardware or viewport sizes.

| View/settings | Normal redraw | Float redraw |
| --- | ---: | ---: |
| PAT2 SPH, saved top view, size multiplier 1 | 7.7 ms | 10.1–10.3 ms |
| Sharp particles, camera, size multiplier 1 | 9.7–9.8 ms | 10.0–10.1 ms |
| Sharp particles, camera, size multiplier 10 | 77.5–77.9 ms | 132.6–133.6 ms |

The large-radius case shows a substantial cost, consistent with heavy overlap
making framebuffer blending/bandwidth dominant. Modest-radii cases had a much
smaller measured cost. Inspecting the screenshots showed additional faint
structure in the float pass, particularly in the sharp-particle camera view.
It is an appearance difference, not evidence that additional particles were read.

Retained comparisons:

- PAT2: [normal](pat2-normal.png), [float](pat2-float.png), [timings](pat2.json).
- Sharp/smaller radii: [normal](sharp-small-normal.png), [float](sharp-small-float.png), [timings](sharp-small.json).
- Sharp/large radii: [normal](sharp-normal.png), [float](sharp-float.png), [timings](sharp.json).

The final standalone launcher itself was exercised using PAT2 with
`--launch <blend> --benchmark --quit`. All final comparisons completed without
draw errors. Screenshots were inspected. The first attempt failed because the
BoolProperty callback signature was variadic rather than explicitly two arguments.
It was corrected. A subsequent exploratory run had first-run/security dialogs
over the view. Those measurements were discarded, and isolated preferences plus
explicit trusted startup produced the retained usable-view comparisons.
No production regression suite was run because no production code changed.
The maintained script/inventory audit is the applicable structural check.

The trial is complete. Rhys requested a production option, off by default. See
the linked implementation report for current status and checks.
