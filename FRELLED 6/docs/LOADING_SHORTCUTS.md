# Auto import and Quick preview — 2026-09-13

Both buttons are now enabled in **Main data controls**, using the same busy/render guards and cancellable worker/staged-import path as Load data. Stage 3 is complete by Rhys's instruction; these are the requested Stage 4 loading features. 2D heightfield remains deferred.

## Auto import

1. Run the existing external levels operation with an auto-import request. Read finite physical FITS values and compute NumPy linear percentiles `[0, 100, 50, 95]` in one pass.
2. Export/reuse all three projections at sparse factor 0, linearly encoded between the exact 0th and 100th percentile values.
3. Commit a new single-volume 3D view with the FRELLED property defaults. Set export min/max to the 0th/100th values and live opacity min/max to the previously computed 50th/95th values. The normal initial spectral stretch is Nx/Nz, and the viewport uses Full data shading.

Defaults include Grey/white, opacity 0.1, Clip Alpha 0, neutral brightness/contrast, Show FITS on, independent colours/log opacity/log colours/velocity colours off, default percentile cuts, and all projection switches on. Both appearance banks are replaced. Additional entries and component mode are cleared **only on successful commit**. Blender preferences, keymaps and render-engine settings are not reset.

The old view and settings stay available while work is pending. Source identity is checked between levels/export and before commit. Cancellation or failure keeps the previous view/settings. A cube with no finite values or a constant finite range fails with an explanation; no arbitrary artificial range is substituted. Equal 50th/95th values are retained and follow the existing equal-endpoint transfer behaviour.

## Quick preview

Read the FITS header and choose the projection with the fewest original slices: XY for shortest Z, XZ for shortest Y, ZY for shortest X. Stable tie order is XY, XZ, ZY, so an exact cube uses XY. Export/import only that projection, retaining sparse factor, export bounds and the existing display settings.

Unlike normal reload, preview preserves live opacity/colour ranges, palettes, logs, tint, brightness/contrast, opacity/clipping, spectral stretch, viewing mode and appearance banks. In a component view it retains the selected row while reloading the main file. In a multi-volume view the retained entries use matching cached coverage under the existing aligned-grid rules; unavailable matching coverage fails safely. Successful commit sets both sets of projection toggles to the chosen projection. Failure/cancellation keeps the previous settings. Existing export-range restrictions still constrain live sliders.

## Implementation and validation

Source: `viewer/loading_shortcuts.py`; integrations in jobs/volumes/ui. `fits_data.py` and `External_RenderImages.py` add only the four-percentile levels branch; ordinary two-percentile levels and scalar encoding are unchanged. `cache.py` explicitly accepts the preceding exporter hash, preserving earlier scalar-cache reuse.

Selector descriptions are conditional on the actual button, with no operator title prefix:

- Multi component: `Set the opacity with one FITS file and the colour using another`
- Multi volume: `Display multiple FITS files as fully independent volumes`

Tests/evidence: `tools/check_loading_shortcuts.py`, `check_loading_shortcuts_regression.py`, `check_loading_shortcuts_gui.py`; `work/viewer-checks/loading-shortcuts/`; logs `work/loading-shortcuts*.log`.

- Real tiny FITS exports, including negative and nonfinite values: expected four percentiles/export bounds/live ranges; all FRELLED defaults; replacement of a modified multi-volume 2D view and a differently sized grid; both banks and save/reopen passed.
- Cancellation during levels and mesh construction, injected auto/preview activation failures, constant-range rejection and simulated source-identity change between worker phases preserved the previous scene/settings/resources.
- All shortest-axis choices and exact-cube XY tie; unchanged preview display settings in 3D, 2D and component mode, including component-row selection, passed.
- Ordinary Get data levels retained its requested two-percentile behaviour. A preceding-version scalar cache was successfully resolved. The established independent multi-volume lifecycle passed in a fresh evidence directory, including export-only preservation, missing-image/shape rejection, bank persistence and source cleanup.
- Both real panel operators ran in a disposable GUI with isolated preferences. The inspected screenshots show Auto import's full export range and percentile opacity range/defaults, then Quick preview retaining the chosen Hot palette, opacity and live range while loading XY only.

An initial implementation check exposed that Blender StringProperty RNA lacks `is_array`; the defaults helper now handles this and the complete checks pass. No dense-cube/FPS, new renderer suite, natural mouse responsiveness, or 2D heightfield work was performed. User feedback on the two shortcuts is next. Restart through the existing launcher; the master blend was not edited.
