# Independent multi-volume display

Implemented 13 September 2026, following Rhys's selection of interleaved planes. Both 3D and 2D independent overlays are implemented. **The two-file component mode is deliberately excluded** and remains a future task. Stage 3 is not marked wholly complete; interaction feedback is still welcome.

## Using the controls

Restart Blender through the existing `Open_FRELLED_v6.0.0_dev.cmd` launcher to load the updated external Python source. The master blend was not changed.

1. Load the first FITS file as before. The **Multi-volume display** panel is collapsed by default, keeping the ordinary single-volume interface compact.
2. Press **+** to choose another FITS file, then **Load selected file** to add it. Choosing alone starts no work. Adding uses the current export range, projection selections and sparse factor. Set the export range in Main data controls before adding a source which needs different bounds. Dimensions are checked before exporting images. [Subsequent refinements and synthetic samples](MULTI_VOLUME_REFINEMENTS.md).
3. Select a list row to edit that volume through the existing Display controls and Advanced display controls. Other volumes remain displayed. Names can be edited to distinguish entries, including repeated uses of the same FITS file.
4. Each row's eye toggles that volume; **Show FITS** remains the global switch. Visibility preserves its stored opacity. Hidden entries still consume resources and may incur draw cost.
5. Up/down arrows change the priority at coincident slices: the upper entry is in front. Geometric depth still takes precedence between different slice positions. The order remains stable from either viewing side.
6. **Reload selected** replaces only the active entry when multiple volumes are loaded. **−** removes the selected entry; removing the last entry returns to an empty viewer. Source FITS files and disk caches are retained. Use Show FITS for temporary global hiding.

Every volume has independent palette, tint, colour/opacity ranges and log choices, opacity, Clip Alpha, brightness/contrast and Affect transparency. Each has separate remembered 2D/3D appearances. Selecting another row restores its export bounds in Main data controls and its display settings in the existing panels.

In multi-volume 2D, all entries use the same original slice index, and opacity controls are enabled. Contributions composite over black; their initial overlay opacity is 0.75. This can make faint emission darker than ordinary opaque single-volume slices. Returning to one entry restores the opaque 2D shader. Velocity colours are disabled while multiple entries exist, including when all but one are hidden; remembered single-volume velocity settings return when appropriate.

Viewing mode, original-index timeline, projection switching, spectral stretch and global visibility belong to the assembly. Stretching remains about the accepted origin along Blender Y. Adding, removing or reordering preserves stretch and framing. First import and ordinary single-volume replacement now default to Nx/Nz (Stretch to cube); replacement retains its framing behaviour. No live material edit reconstructs meshes or launches conversion.

## Alignment and loading contract

Inputs must already be registered on the same pixel/channel grid and have identical dimensions. No WCS alignment, offsetting or resampling is performed. All entries must supply the same imported projections and original slice indices. Different export bounds and supported scalar encodings are allowed between sources.

Import-only uses existing caches and starts no worker. A requested common projection/sampling change can reuse matching cached coverage for other entries. If another entry cannot supply the requested grid, the operation fails with a console explanation and retains the existing assembly; it does not silently omit that entry or generate its missing projections. Export-only retains the displayed assembly and appearances. A failed replacement may leave successfully exported cache files available for reuse, as before.

Construction is staged and yields between batches. Cancellation, unavailable coverage, mismatched dimensions, changed source identity and construction/activation failure retain the previous viewer. Source identities are checked again before committing. GPU preparation follows the existing best-effort warm-up mechanism and restores the view; it is not a guarantee against all future driver compilation or eviction pauses.

## Architecture and persistence

`viewer/volumes.py` owns the version-1 volume registry: stable entry IDs, source-image ownership tokens, source identity/manifest, visibility, editable name, and per-mode appearance banks. The selected entry uses the existing scene controls as its editing surface. Small parameter images preserve fast live updates.

Each prepared mode has one mesh object per imported projection. A 3D mesh contains a plane for each entry at every retained original slice coordinate. A 2D mesh contains one coincident quad per entry. Each plane has the normal independent material and the entry's shared appearance group. This does not enlarge a single shader as the entry count grows and introduces no fixed volume-count limit. Practical memory, material and draw limits remain.

Material ordering reverses physical depth groups while retaining entry priority within a tied group. The shader uses the existing linked or independent transfers; multi-volume 2D selects the transparent branch, while ordinary single-volume 2D selects its existing opaque branch. Velocity Enable is suppressed in the effective parameters for multiple entries without destroying the remembered choice.

Source image ownership is separate from assembly ownership. Rebuilding the assembly reuses scalar images and keeps source caches available for the other mode. Repeated entries for the same source identity and encoding/bounds can share image datablocks while retaining separate appearance groups. Removing one such entry does not dispose another's images. Removing the final reference retires that source's images. Assembly teardown uses Blender's batch removal API instead of individual datablock removal.

Inactive modes are prepared lazily for the current entry list. Structural edits retire the old mode meshes; stored appearances and scalar images survive. The next switch prepares only the common loaded projections, with the existing stretch and timeline conventions. 2D resolves every needed image before changing bindings; a genuinely unavailable image hides the incomplete overlay, with recovery when it returns. Already available in-memory images can remain usable even if their external file disappears, as with the existing image cache.

Old single-volume viewers are adopted in place: meshes, scalar contents, live settings and shader parameters remain unchanged, while source ownership and entry metadata are added. Missing fields in older appearance snapshots receive compatible defaults. Registry, selection, names, visibility and appearances persist in the blend; palette/control images are packed on save. Scalar PNGs remain external dependencies. Saving during staged work cancels that work before serializing the existing scene.

Implementation paths: `viewer/volumes.py`; integrations in `geometry.py`, `jobs.py`, `modes.py`, `runtime.py` and `ui.py`. The scalar exporter/cache format, scientific sampling helper, native-axis convention and supplied FITS files were not changed.

## Checks actually completed

Evidence directory: [`work/viewer-checks/multi-volume-implementation/`](../work/viewer-checks/multi-volume-implementation/).

| Area | Completed checks / evidence |
| --- | --- |
| Real loading | Tiny structured FITS sources exported through the normal worker, different bounds and linear/log encodings; aligned addition and rejection of a different shape. `lifecycle.json` |
| Source and assembly ownership | Import-only additions through eight entries with no exporter allowed; duplicate-source image sharing; removal preserves remaining references; common projection reduction; lazy modes exclude omitted projections. `cache-lifecycle.json` |
| Independent state | Active selection restores appearances; distinct mode banks; alpha/colour ranges and visibility; selected reload preserves overlay opacity and edited name; reordering preserves selected ID; removal restores opaque single-volume 2D and remembered velocity settings. `lifecycle.json`, `migration.json` |
| Geometry/playback | One object per projection, stable depth/tie ordering from both sides, sparse original indices, all three projections, synchronized 2D textures and positions, shared stretch. `lifecycle.json` |
| Rendering | **40 production-mesh Eevee comparisons**, including asymmetric structured fields, six principal views in both modes, mixed encodings, negative export minima, independent colour edits, reversed ranges and hidden entries. Maximum RGB error **0.001722**, alpha error **0.001804**, relative to float64 compositing of the quantized PNG values. Colour-only edits leave alpha pixel-identical. `renders.json`, `asymmetric/renders.json`, corresponding EXRs |
| Failure handling | Cancellation before construction and after allocations; injected material and activation failures; absent cached coverage; missing-image recovery; worker cancellation; source changed during construction. Resource/appearance retention checked. `lifecycle.json`, `cache-lifecycle.json`, `migration.json` |
| Persistence/migration | Multi-volume save/reopen, packed parameter images, selection and mode settings; adoption of the accepted M33 voxel-coordinate viewer with unchanged mesh coordinates/datablocks, image count and appearance parameters; older incomplete snapshot defaults; final removal releases viewer resources and loading again from empty succeeds. `lifecycle.json`, `migration.json` |
| Visible interaction | M33 with two entries, six orbit directions, selected controls, eye toggles, actual timeline playback and stable resources during range edits. GPU preparation restores framing. One bounded NGC2903 XZ subset, **69 retained slices shared by two entries**, checked in both modes. No export workers or FPS suite in this GUI check. `gui.json` |
| Actual panel layout | Master layout with trusted startup, Volumes expanded, selection/rename/eye/add/remove/order controls, ordinary controls reused in 3D/2D. Screenshots inspected. `panels.json`, `M33-volume-panels-3D.png`, `M33-volume-panels-2D.png` |

The large-cube GUI checks use two entries from the **same source**, with different appearances, to bound cost and verify shared-image handling. Independent, different FITS fields are covered by the tiny structured and asymmetric tests. This is not a full-size multi-tracer stress benchmark. Prior [Step 1 performance results](MULTI_VOLUME_EXPERIMENTS.md) remain historical measurements of the prototypes; no new FPS claim is made for this implementation.

Test scripts: `tools/check_multivolume.py`, `check_multivolume_cache.py`, `check_multivolume_render.py`, `prepare_multivolume_asymmetric.py`, `check_multivolume_migration.py`, `check_multivolume_gui.py`, `check_multivolume_panels.py`. Background tests use Blender `--background --factory-startup --python-exit-code 1`; GUI tests use isolated preferences and disposable outputs. The panel check uses the trusted master with `--enable-autoexec`, as the launcher does.

Test corrections: an initial render included Blender's unrelated default cube; it was removed from the test scene before comparison. The missing-file test initially still had a usable cached image and later missed its relative path; the corrected test removes an unbound cached buffer and checks recovery. An initial GUI screenshot selected Blender's View tab, and a later disabled-autoexec warning obscured the controls; the final panel check used the actual master and trusted startup. These were fixture/harness corrections, not reported production rendering failures.

## Remaining uncertainty and scope

Rhys's natural mouse/slider and visual feedback remains the next checkpoint. GPU capacity, full-size independent multi-tracer loads, dense eight-volume interaction, other rendering backends/GPUs, and optimized incremental add/remove are not established by these bounded checks. Material rebuilding and first-use shader work can still pause. Shape matching assumes user-provided scientific alignment. Existing save/portable-cache limitations remain, including native Blender close-save routing described in CURRENT.

The two-file colour/opacity component mode, WCS alignment, per-volume spatial transforms, velocity overlays and later visualization features are not part of this change. The master SHA-256 remains `B307D7F9CFA53906AAC24E635B2AF946670114AEEDC95560AA5EA7BDAF9529AA`.
