# Column opacity and logarithmic appearance — 27 October 2026

## Behaviour

Rhys requested a column-based opacity option and independent logarithmic scaling
for opacity and colour, keeping the compact panel. He confirmed that each selected
column should use its full range in the current frame, for both appearance values.

The appearance rows are now **Opacity, Colour, Size**. Opacity and colour each have
the value/colour scheme, source column and "Log" checkbox on one row. Size retains
its value and source, with no logarithmic option. The log checkboxes are aligned,
and are disabled for "Custom" values while retaining their saved flags.

- "Custom" opacity retains the original uniform 0–1 slider and saved value.
- Selecting an opacity column maps its current-frame minimum and maximum to 0–1.
  The slider becomes a separate multiplier, reset to 1 when a column is selected.
  The normal slider range is 0–1. Larger typed multipliers are permitted, with final
  opacity limited to 0–1. Source values are not excluded from the range mapping.
- A constant opacity column uses the multiplier uniformly, including single rows.
  A constant colour column retains its existing colour-scheme midpoint.
- Opacity and colour update independently for every frame. Their logarithmic
  options use the existing FITS shifted-log transfer, including its treatment of
  zero/negative endpoints. Positive decades such as 1, 10, 100 map to 0, 0.5, 1.
- New sources default to "Custom" opacity. Reloading an unchanged schema and
  saving/reopening retain selected columns, the multiplier and both log flags.
  Changing the schema clears the opacity selection alongside colour and size.

`viewer/particles.py` owns the new saved controls and compact rows.
`particle_runtime.normalised_column` shares `transfer.remap` with FITS. The packed
particle data now carries per-row alpha. GPU N-body, GPU SPH and native N-body use
that same buffer. Appearance stamps include all new settings. Size and vector
appearance are unchanged. No shader, reader, input file, template or launcher
changes were needed. Full particle help remains a placeholder.

## Validation

[Background checks](background-checks.json): **31 assertions passed**, covering
defaults, current-frame normalization, opacity multipliers and endpoint limits,
independent log flags, positive decades, small units, zero/negative ranges,
constant/single-particle columns, Custom restoration, source/schema changes,
immediate GPU/native/SPH data updates, animation and save/reopen persistence.

[Viewport checks](viewport-checks.json): **nine assertions passed**. Actual GPU and
SPH particles changed brightness with column opacity and logarithmic scaling.
Native particles showed the same qualitative changes. Log colour altered the
rendered middle value while Custom opacity remained uniform. Undo restored the
columns, multiplier and independent log flags.

GPU/SPH measurements use framebuffer readback decoded from sRGB. Native Eevee
colour is composited separately, so its measurements use final screenshot pixels,
also decoded to linear RGB. The first test attempted native readback through the
overlay buffer and returned black despite visible native particles. This was a
test-harness correction, not a production rendering change.

Inspected screenshots: [Custom defaults](custom.png),
[final compact rows](compact-controls.png), [GPU log opacity](gpu-log-opacity.png),
[native log opacity](native-log-opacity.png). A short final layout-only run checked
the complete labels after reserving space for the two checkboxes.

[Maintained regression selection](regression-results.json) passed all three entries:
`particle_appearance`, `stage20_refinements` and `stage21_sph`. The background check
is registered in the manifest and the viewport utility is manual validation.
The inventory audit passes at 387 tools and 123 selected entries. The complete
suite was not run. Disposable GUI evidence remains under
`../User Stuff/Testing/Stage24 particle appearance/`, with background reports under
`../User Stuff/Testing/Runs/1f615492a462/`. Rhys's real-data appearance UX check is next.
