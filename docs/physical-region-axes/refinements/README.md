# Physical axes refinement — 23 October 2026

Rhys reviewed the initial feature and requested faster generation, one row of
distance/systemic controls, and simpler tooltips. These refinements await his
manual review. Phase 3 completion has not been declared.

## Calculation cost

The delay was scientific-coordinate overhead, not drawing. A profile of one
selected M33 cuboid, using the same bounds in both coordinate modes, recorded
4,226 physical-coordinate evaluations. Constructing and transforming Astropy
sky-offset frames on each call accounted for 15.22 seconds of 18.55 seconds.
The common tick solver called this adapter repeatedly while finding crossings.
Axes drawing took about 0.01 seconds.

`physical_axes.PhysicalSource.set_projection` now caches the spherical rotation
matrix for the region centre. `evaluate` rotates unit vectors with NumPy and
recovers longitude/latitude offsets using atan2. This is the same sky-offset
geometry, without constructing frames at every root-solver step. WCS evaluation,
distance calculation, tick solving, units and saved models retain their existing
paths. Error messages use the shortened checkbox name, "Systemic".

| Profiled generation, one M33 region | Before | After |
| --- | ---: | ---: |
| WCS | 0.433 s | 0.438 s |
| Physical | 18.550 s | 0.772 s |

Physical generation was about 24 times faster in this profiled check. These
figures include cProfile overhead. In a live Blender viewport, three ordinary
generation calls had medians of 0.298 s for WCS and 0.541 s for physical axes.
This is a bounded fixture comparison, not a general performance guarantee.

## Controls and wording

All four controls now share one row with two equal columns. The first contains
the internally labelled "Distance" field and its unit dropdown. The second
contains "Systemic" and the internally labelled H0 field. Its units remain in
the tooltip. The disabled states are retained.

The individual distance, systemic and H0 tooltips no longer say to press
"Generate". The WCS/Physical toggle tooltip instead says, "Changing any settings
here requires regenerating the axes". Normal appearance controls retain their
live behaviour.

## Checks

- 62 numerical/lifecycle checks passed, including the original 55 and seven
  direct comparisons of the cached rotation against Astropy's spherical offsets
  (scalar/batch XY/XZ/ZY plus Galactic coordinates). Existing independent
  spherical-rotation tick checks also passed. Spectral world ticks remain
  identical in all three projections.
- Nine native GUI checks passed, including saved-project reopening, redraw,
  all three control states, the row at the maintained viewer's approximately
  510-pixel sidebar width, and live regeneration in both modes. The manual,
  systemic and WCS control screenshots were inspected. A native hover capture
  confirmed that the toggle displays the regeneration guidance.
- The first visual run used Blender's narrow factory sidebar and showed the
  expected label truncation. The review script now resizes only its disposable
  window to the maintained viewer width. No product sidebar size or user
  preference was changed.

`tools/profile_physical_region_axes.py` writes before/after call profiles.
`tools/check_physical_region_axes.py` and `tools/review_physical_region_axes.py`
contain the extended checks. Disposable outputs remain under
`%TEMP%/FRELLED-stage17/Physical region axes/` through `viewer.work_paths`.
Broad scientific/provider/performance suites were not rerun. Undo/redo and
animation generation were not separately tested.

## Retained evidence

- [Before profile](profile-before.json), [after profile](profile-after.json),
  [live viewport timings](gui-timing.json)
- [Numerical checks](checks.json), [GUI checks](gui-checks.json)
- [Manual distance](physical-manual.png), [Systemic](physical-systemic-controls.png),
  [WCS](wcs-controls.png), [XZ physical axes](physical-xz.png),
  [coordinate-mode tooltip](coordinate-mode-tooltip.png)
