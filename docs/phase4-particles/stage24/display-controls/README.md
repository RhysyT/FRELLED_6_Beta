# Display controls for particles — 27 October 2026

## Behaviour

"Track" now shares its own row with **Enable display controls**, below the source
file row. The new toggle defaults off. When enabled on the selected component,
the existing **Display controls** panel identifies that particle component and
edits its saved appearance settings. Selecting another component shows its own
settings if enabled, otherwise the normal FITS controls. Other enabled components
keep their own saved transfers. Particle and FITS settings are stored separately.

The particle version of the panel provides the existing colour scheme, opacity
Min/Max and Log, colour Min/Max and Log, and "Independent" option. The controls
refer to the columns selected in "Particle display", for both tables and FITS
images. New image sources continue to select "Data value" for both properties.
The colour scheme and log controls edit the same saved values as the particle
panel. Linked colour uses the opacity bounds and log flag, evaluated on the
selected colour column. Independent colour retains its own bounds and log flag.
The particle panel's colour Log checkbox is disabled while that transfer is linked.

On first enabling, each column starts with its full current-frame numeric range,
preserving the preceding appearance for nonconstant columns. Independent colour
starts enabled, matching the preceding separate particle transfers. Changing a
selected column or choosing a new source initialises the corresponding range.
Reloading an unchanged source, animation, undo and saving/reopening retain the
chosen numeric cuts. Slider dragging uses the initial column range. Typed cuts
may extend beyond that range. The cuts remain fixed across animation frames.

Values below/above the chosen range map to its endpoints, suppressing the effect
of extreme outliers on intermediate values. The opacity multiplier still applies
after mapping. Crossing Min/Max reverses the transfer. Equal endpoints map to
zero, matching the FITS transfer, including when the source column is constant.
Logarithmic mapping uses the existing FITS shifted-log convention.

"Custom" colour and opacity remain fixed values, ignoring their range controls.
Their unused controls are disabled. Linked colour with Custom opacity can still
use the shared range in the left column. Size, vectors and particle positions
are unaffected. Disabling the toggle returns to the normal current-frame range
mapping, retaining the saved cuts for later re-enabling.

Base colour, Clip alpha, base opacity, Show FITS and Region clip are disabled in
the particle version of the panel. The viewport Shading selector remains available.
The normal FITS panel and its saved settings remain available when the active
particle's toggle is off.

## Implementation and limits

`viewer/particles.py` owns the saved toggle, linking option, per-component range
fields and panel drawing. `ui.py` routes the existing panel to the selected enabled
component. `particle_runtime.py` applies raw numeric cuts before the existing
colour scheme/opacity mapping. `runtime.tick` notices edits to the range fields
and updates the particle appearance buffers. No shader, reader, template, launcher
or project-storage change was required. Full particle help remains a placeholder.

Range edits recompute per-particle appearance and upload updated buffers. This is
the existing appearance-update approach, rather than a shader-only adjustment.
Very large-cloud editing responsiveness was not measured in the automated checks. Rhys reported that
PHANGS and a larger AGES cube (~130 million voxels) could load before this change.
These were not opened in these checks. M33 was the only astronomical image input.

## Validation

[Background checks](background-checks.json): **34 passed**, covering initialisation,
outlier clipping, independent/linked ranges and logs, reversal, equal endpoints,
Custom values, FITS-setting isolation, component selection, disable/re-enable,
reload, fixed animation cuts, all M33 finite voxels, GPU/Native/SPH data and
save/reopen. Small text fixtures isolate the numerical expectations. The first
animation fixture accidentally retained the previous single-frame range. Setting
that fixture's Start/End to automatic before loading corrected the test setup.

[Viewport checks](viewport-checks.json): **16 passed**. Real range-field edits were
detected through the normal UI timer. Equal opacity endpoints hid the M33 cloud.
Median-to-95th-percentile cuts revealed structure, independent log colour altered
the displayed map, undo restored the cuts, and SPH/Native used those same ranges.
The second run scrolled the panel into view so the actual fields could be inspected.
Screenshots: [full range](full-range.png), [narrowed ranges and controls](narrowed-ranges.png),
[Native with narrowed ranges](native-ranges.png). Front-on small points retain the
previously documented grid aliasing.

[Focused regressions](regression-results.json): **seven entries passed**, including
both new checks, particle appearance, image import, image viewport/batching,
Stage 20 refinements and Stage 21 SPH. The full suite was not rerun. The inventory
audit passes with 391 current tools and 127 selected entries.

Disposable evidence is under `%TEMP%/FRELLED-particle-display/Runs/`, runs
`beb5e1bb1cb6`, `24c916f34bf1`, `081a0a2d54b9` and `2ace3233ea85`.
No unrelated code bugs were fixed.

## Accepted real-data review — 27 October 2026

Rhys accepted Stage 24 as complete. With careful settings, M33 gave a usable
display, while larger cubes became impractical. The AGES VC1 subset (~130 million
voxels) displayed, but was at the edge of usability. This is Rhys's manual result,
not an additional automated large-cube test.

Future help should explain that FITS particle voxels are possible but not normally
a good choice. About 10 million particles is a system-dependent practical guideline,
not a software ceiling. Full help remains deferred. Stage 25 is next.
