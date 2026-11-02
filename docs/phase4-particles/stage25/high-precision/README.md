# High precision particle display — 2 November 2026

Rhys confirmed the toggle functions correctly. The responsive header correction
below is ready for review. Rhys completed the
[isolated float-buffer trial](../precision-preview/README.md), found both modes
useful, and requested a normal toggle without favouring either appearance.

## Behaviour and placement

**"High precision"** is a toggle on the particle-count row. Its right edge aligns
with the component list underneath. The existing help icon remains to its right,
above the list's add/remove controls. The tooltip is exactly:

> Display particles with high-precision colours.

The scene-wide setting defaults off, including for older files with no saved
field, and survives project save/reopen. It affects sharp GPU and SPH particles.
It does not change native N-body rendering or particle data/appearance settings.
Switching only requests a redraw. Source reads, packed arrays, textures containing
particle attributes and vector appearance are not rebuilt by this toggle.

The maintained template and launchers remain unchanged. Reopening a viewer loads
the updated external source and makes the toggle available. The earlier trial
launcher remains a historical investigation tool, not the normal route to this
feature. No help-file expansion was requested or added.

## Rendering and limitations

`viewer/particle_precision.py` owns the reusable RGBA16F viewport colour target,
32-bit float depth target and compositor. Sharp particles use alpha-over
compositing, SPH uses additive compositing. Separate group passes retain those
two operations and share one allocation. Sharp particle depth survives into the
SPH group. Viewport, scissor, blending and depth states are restored afterwards.
`particle_runtime.draw()` selects this pass when the saved setting is enabled.
Normal drawing is unchanged when it is disabled. Vectors retain their preceding
draw path. Float resources are released by the existing particle lifecycle on
file load, undo/redo restoration and unregister. Viewport resize replaces its
target, and ordinary toggling reuses it.

Allocation is lazy: default/off and native-only scenes allocate no float target.
The optional target adds roughly 12 bytes per viewport pixel, about 24 MiB at
1920×1080. The trial's overlap-dependent performance cost still applies. Settled
million-particle benchmarks were not repeated for this integration.

The trial's separate-depth limitation is retained. Native-scene depth is not
copied, so mixed native objects/axes/FITS may occlude GPU particles differently
with "High precision" enabled. Blender's installed public Python GPU API provides
neither a depth-attachment accessor nor a GPU depth blit. A CPU depth readback
was not added. Normal FITS volume rendering itself retains its existing Eevee
path. FITS loaded as GPU particles uses this option like any other particle source.

Export continues to use its existing float capture path, independently of the
live toggle. This does not introduce an export-quality setting or promise exact
live/export matching in all scenes. A float-pass error disables the option,
reports the issue in component status and falls back to ordinary drawing without
discarding loaded sources or valid renderers.

## Validation

Six distinct maintained entries passed across the retained
[initial focused run](focused-regressions.json),
[render/control run](render-regressions.json) and
[final header-layout run](layout-regressions.json): particle precision background
and viewport, particle camera/buffer updates, particle animation background,
existing particle Display controls viewport and particle animation viewport.

The new [background check](background-checks.json) has nine assertions: default
off, exact tooltip, no repack, lazy allocation, maintained save helper, persistence,
old-file fallback and unregister/re-register lifecycle. The
[final viewport check](viewport-checks.json) has 17 assertions. It reads actual
final-window screenshots of deliberately faint overlapping sharp and SPH points,
opaque GPU points and native points. At the central probes, ordinary/float RGB
values were respectively 0/167 for sharp overlap and 67/185 for SPH. Opaque and
native samples stayed at 123 in both modes. Retained
[measurements](measurements.json), [normal UI](normal.png) and
[enabled UI](high-precision.png). The layout was inspected: the toggle and list
container end together, with the help icon above the add/remove buttons.

The viewport check also verifies return to the ordinary image after toggling off,
allocation reuse, unchanged export colour between live modes, native-only display,
deliberately induced float failure with standard fallback, preserved sources and
resource cleanup. Existing controls passed 16 assertions, including actual M33
range/opacity/colour changes, undo and GPU/SPH/native displays. Existing animation
passed 58 assertions, including GPU/SPH/native image capture and mixed M33 checks.
The structural inventory audit passed: 397 tools and 134 scheduled entries.
The full suite was not run.

The final header alignment was refined after the first successful GPU checks to
align to the list container rather than to the outer panel edge. The focused
viewport check was rerun and passed with that layout. No unrelated bug fixes
were included, and earlier user edits were left alone. Stage 25/Phase 4 acceptance
remains outstanding.

## Responsive header correction

Rhys found that the first header stopped expanding once its nested aligned rows
reached their intrinsic width. The count is now a direct flexible label, followed
by a single right-aligned group containing the toggle and help icon. This leaves
the count label to take up spare space as the panel grows, while preserving the
fixed button widths and their spacing. Rendering and saved settings are unchanged.

The production panel drawing was inspected in the normal sidebar and in controlled
popover layouts at three widths (approximately 424, 624 and 824 pixels). In each,
the help icon is centred above "+", and the toggle's right edge follows the list
container. Retained [narrow](alignment-narrow.png), [medium](alignment-medium.png)
and [wide](alignment-wide.png) screenshots. These are width-controlled renderings
of the same production panel draw function. Initial synthetic sidebar drags did
not change its width, so those attempts were not treated as resize verification.
No rendering regressions were rerun for this cosmetic-only change.
