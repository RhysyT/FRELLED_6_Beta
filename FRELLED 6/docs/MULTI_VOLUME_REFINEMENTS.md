# Multi-volume loading refinements and user samples

13 September 2026. Follow-up to [independent multi-volume display](MULTI_VOLUME_DISPLAY.md).

## Changes

- Rename Volumes to **Multi-volume display**, collapsed by default, with the requested internal label. Display controls remains open; both Advanced panels and Velocity colour map default closed. Existing saved user layouts can retain their own expansion state.
- Choosing a file with **+** now only fills an additional-file field. **Load selected file** performs the addition; the field clears after a successful add and remains on failure. Loaded-row selection continues to choose which appearance to edit.
- Before cache lookup or conversion, additions and replacements within an existing multi-volume assembly check FITS dimensions against the loaded grid, irrespective of cache availability. A mismatch raises an error without launching a worker. Export-only remains independent, and single-volume replacement can still change dimensions.
- `viewer/fits_metadata.py` inspects image headers without accessing pixel arrays, following the established primary-preferred/unambiguous-extension and singleton-axis selection rules. The exporter retains its existing data reader and byte identity, preserving scalar-cache reuse. Final construction validation still protects against source changes after preflight. Gzip streams may need decompression to reach later HDU headers; preflight performs no scalar conversion or PNG export.
- First import and ordinary single-volume replacement now set spectral stretch to **Nx/Nz**, using original dimensions. The same helper supplies the Stretch to cube button. Add/remove/reorder, lazy modes, saved-viewer reopening, export-only, cancellation and failure retain the existing shared stretch. This scales spectral Blender Y; spatial dimensions remain unchanged.

## Samples

Four structured float32 FITS files are in [Synthetic FITS samples](../../Synthetic%20FITS%20samples/README.md): three at M33 dimensions and one at NGC2903 dimensions. Values span 0–1, with shells, filaments, tilted layers, knots and faint clouds; 68–74% zero voxels and no noise floor. Headers identify artificial data and pixel coordinates. Supplied source pixels were never read or changed; only dimensions were taken from their headers.

Generator: `tools/create_user_synthetic_cubes.py`. Complete outputs were checked plane by plane for finite 0–1 values, shape and FITS validity; projection previews were inspected. The large sample is approximately 795 MB; each smaller sample approximately 26 MB.

## Validation

`tools/check_multivolume_refinements.py` passed in background Blender:

- Header/data-reader agreement for primary, extension, singleton, four-axis, scaled, compressed-image and gzip FITS files; ambiguous extensions rejected. Header preflight leaves image data properties unloaded.
- First-import automatic stretch; M33/NGC factors; single-volume replacement reset; custom stretch preserved on add, lazy 2D preparation, export-only and cancellation.
- File selection creates no job/resources. Dimension mismatch rejected with exports enabled and disabled, while exporter launch and cache resolution are forbidden by the test.
- Explicit load adds a cached source and clears its pending filename. Existing caches remain reusable. Panel registration/default checks pass.

The existing multi-volume migration/lifecycle check was rerun with the new stretch expectation and passed: old-viewer preservation, worker cancellation, changed-source rollback, selected opacity/name preservation, single replacement, final removal and subsequent reload. Python compilation also passed.

GUI: `tools/check_multivolume_refinements_gui.py` uses the actual master with isolated preferences and trusted startup. Fresh-launch defaults and expanded label/file/load controls were inspected. Three distinct new M33-sized samples were exported/imported as XY-only factor-4 subsets (20 slices each), then prepared in both modes with stretch 3.75. Final viewport screenshots show their combined structures. No FPS suite or NGC image export was run. Evidence: `work/viewer-checks/multi-volume-refinements/` (`checks.json`, `gui.json`, screenshots and disposable review blend). One separate actual-mesh Eevee render of the three-source 2D slice was inspected (`sample-render.png`, `tools/check_sample_view.py`).

Initial short-delay viewport captures were blank despite valid loaded geometry. Captures after a 20-second settling interval show the data; first-use shader preparation can still outlast the existing best-effort GPU warm-up. This was not timed as a benchmark or altered in this update. Natural interaction and full-size overlays remain user checkpoints.

The first test iteration exposed cache invalidation when the existing exporter reader was edited; that refactor was reverted and preflight separated before delivery. A test-only optional panel-class attribute assertion was corrected. The synthetic preview generator initially could not write Matplotlib's user font cache; subsequent runs specify a workspace-local cache. The master blend, supplied FITS and exporter/cache format are unchanged.
