# Projection switching and panel wording

Implemented 2026-09-11. Restart with the existing launcher. Changes are confined to `viewer/ui.py` and `viewer/geometry.py`; the master blend, scalar exporter, transfer functions and rendering defaults were not changed.

## Interface

The palette and independent-colour tooltips use Rhys's requested shorter wording. The two slider headings are now simply Opacity and Colour, with a split-layout gap between their pairs, matching the export/import projection groups. Sparse factor has the requested four-sentence description with newline separators.

The shading dropdown offers **Wireframe, Plain surface, Full data, Fully rendered**, with the requested descriptions. It uses an enum operator to set the current viewport's native `shading.type`; the displayed label is read from that native setting whenever the panel draws. There is no second saved shading setting. This allows FRELLED-specific names without relabelling Blender's controls globally. All four operator choices and their descriptions were checked, and direct native changes remained reflected by the label mapping.

## Switching change

Previously, switching projections toggled `Collection.hide_viewport`. That removes/reintroduces the projection in Blender's dependency graph and caused expensive viewport rebuilding. The new `geometry.apply_projection` leaves committed collections enabled and uses each object's **view-layer hide state** for viewport visibility. Each scene view layer is synchronized; excluded collections are respected. `Collection.hide_render` still selects the render projection and honours Show FITS. Material-slot reversal, projection hysteresis and the 50 ms poll remain unchanged.

When enabling a newly constructed or previously saved disabled collection, one view-layer update creates the object bases before applying hiding. The first lifecycle test caught this requirement; without it a newly imported object could miss its initial hidden state. Ordinary switches need no such update. Necessary assignments remain guarded. No additional stacks, scalar images or materials are allocated for this optimization.

## Measurements and validation

Evidence: [`work/viewer-checks/projection-switch/`](../work/viewer-checks/projection-switch/). Pre-edit source is retained in `baseline/`. Local Blender 5.2.1, RTX 2060, 1250 × 950 window, existing sampled M33 cache with 135 scalar images (40/45/50 retained slices). These checks specifically measure projection switches; the settled FPS suite was not rerun.

An initial comparison (`visibility-experiment.json`, `tools/check_projection_switch.py`) used 24 cyclic switches per method and discarded the first six for summaries. Collection hiding measured **160.32 ms median**, versus **9.14 ms** for object hiding while retaining render visibility changes. Removing render-visibility assignments did not improve that result. CPU material-slot reversal was approximately **0.24 ms**, so it was retained.

The final production-path comparison (`production-switch.json`, `tools/check_projection_switch_gui.py`) used the actual old/new `apply_projection`, all three axes and both signs, with the same saved input and view sequence:

| Median | Previous | Updated |
| --- | ---: | ---: |
| Switch plus synchronous redraw | 181.62 ms | 11.18 ms |
| Python visibility/order update | 0.31 ms | 0.38 ms |

This locates the improvement in Blender's downstream redraw work rather than Python sorting. The control returned to the slower collection method in the initial experiment, so simple warming alone does not explain the difference. These are bounded synchronous redraw measurements, not natural mouse FPS. First-use texture uploads, larger cubes, other hardware and render-engine choices can still introduce delays; dense NGC2903 switching and memory use were not profiled.

Checks completed:

- **13 Eevee renders passed** (`render-checks.json`, `tools/check_projection_render.py`): old/new outputs pixel-identical for both sides of XY/XZ/ZY; all six baseline renders contained visible data. Show FITS off rendered fully transparent. Multiple view layers hid the same non-selected objects.
- **Lifecycle checks passed** (`lifecycle.json`, `tools/check_projection_lifecycle.py`): sampled import-only, 2D/3D changes, hidden-data state, unrelated-object preservation, reversed appearance values, packed save/reopen, stationary missing-image recovery, staged cancellation and scalar export-only. Resource counts remained unchanged by repeated live edits/cancellation. Visibility assertions use object hide state rather than the retired collection flag.
- **Production GUI checks passed**: each switch exposed exactly one expected projection; native shading operations and descriptions matched. The first shading test lost its viewport context after a redraw/screenshot operator; it was corrected to enter a fresh viewport context. The original diagnostic remains in `production-error.txt`; the successful rerun contains both before/after results in `production-switch.json`.
- **Final panel/2D GUI check:** see `gui.json` and `M33-refined-3D-ui.png` / `M33-refined-2D-ui.png`. Disposable master copy, isolated user preferences, cached M33 import, new range headings/gap/shading label, hidden orbit switch, reversed live update and actual timeline playback.
- Source compilation passed. GUI checks used isolated user resources; only task-owned viewer windows were closed. Prior evidence and the master blend were preserved.

Rhys confirms the preceding slider optimization is now truly live and supports free data exploration. This is user acceptance of the prior live-control change. The next useful feedback is whether the new projection switches feel similarly smoother during ordinary use, particularly NGC2903.
