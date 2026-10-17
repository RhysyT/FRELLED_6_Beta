# Advanced file options and live transfers

Historical implementation/validation record. [2026-09-11 refinements](DISPLAY_REFINEMENTS.md) supersede the panel layout, companion-export option and shader version below; scalar sampling/cache behaviour remains.

Implemented 2026-09-10. External Python remains authoritative; restart with the existing launcher to use the changes. The master blend was not changed. Stretching and further visualization features remain deferred.

## User behaviour

Advanced file options has independent export/import XY/XZ/ZY toggles (all initially on), Sparse factor (initially 0), optional coloured PNG companions (initially off), a copyable last-export-folders field, and the native viewport shading selector. Load data remains the only processing action. Empty import selection means export-only; empty export selection means cache import-only; both empty disables Load. Missing requested import projections are listed and skipped. If none are available, the existing view remains. A failed operation retains the preceding view.

Toggle/sparse changes apply on the next Load, not to the current dataset. Orbiting picks the best imported projection with the existing hysteresis. Mode changes prepare only that dataset's imported projections. Export-only leaves the current dataset, live appearance, frame and Blender data resources unchanged. Import-only uses automatic cache lookup, still requiring the selected original FITS file to exist for source-identity verification. There is no arbitrary-image/manifest browser.

Sparse sampling follows paper section 2.1: axis length N, shortest cube axis m, factor f. With f=0 the stride is 1; otherwise it is f*max(1,floor(N/m)). Indices start at zero, with no forced last slice. M33 counts XY/XZ/ZY are 80/270/300 at factor 0, 80/90/100 at factor 1, and 40/45/50 at factor 2. The spectral axis is not assumed to be shortest. Both viewing modes use these indices. Geometry retains original voxel-centre coordinates and full original dimensions; per-slice opacity is not compensated. In 2D the timeline enumerates retained images, while the UI also shows the original one-based slice number. The initial frame is the lower middle retained image.

Display controls now owns live Log scale and Independent colours. Linked appearance is the default. Enabling independent colours for the first time copies the main live range/log choice; subsequently toggling independence remembers its separate settings. Its two sliders and Log colours govern colour only, while the main range/log controls govern opacity. The opacity-only controls are disabled in 2D. Mode appearance banks store the new settings separately. Successful imports reset both ranges to the export bounds but retain the other appearance choices.

Optional colour companions are opaque 8-bit sRGB PNGs. They use the effective colour stretch, palette, brightness/contrast and tint, excluding opacity and Clip Alpha. The recipe is frozen at Load. A changed source/export range uses the new export bounds; the same source/range uses the active effective colour limits. Scalar images are neither replaced nor recoloured. Companion output always runs in a separate external job, including for scalar cache hits.

Shading binds directly to the current viewport property. Startup/reloading no longer forces a saved shading choice. First import into a fresh viewer selects Material Preview. Expanded controls can require ordinary sidebar scrolling; the folder and shading labels occupy their own rows to avoid truncation.

## Architecture and compatibility

- `viewer/sampling.py`: shared sampling, version-1 normalization and manifest subsets.
- `viewer/cache.py`: compatible coverage resolution. A complete projection can satisfy a sampled subset; missing required indices cannot. Projections merge only within matching source identity, shape, HDU, bounds and scalar encoding. Requested log encoding is preferred, with supported alternate encoding fallback. Invalid projections are skipped independently. A specific pre-change exporter fingerprint is explicitly accepted for version-1 caches; arbitrary exporter changes are not treated as equivalent.
- `viewer/jobs.py` and `External_RenderImages.py`: selected export/import stages, source checks, optional external colour phase and transactional activation. The existing automatic worker policy and contained Windows process tree remain. Only requested missing export projections are generated. No worker is launched for import-only. Cancellation removes staged Blender resources, stops owned processes and removes the temporary working array; successful caches and failed-job diagnostics remain.
- Version-2 request/result records add selected projections, sparse factor, explicit original indices and `frelled-uint16-normalized-v1` encoding. The existing low/high/log settings still describe the scalar image encoding. Loaded manifests may reference compatible PNGs from several cache directories. Version-1 saved manifests are read as contiguous original indices without rewriting the original files.
- `geometry.py`, `modes.py` and `runtime.py`: sampled mesh construction and 2D positioning, actual projection-set readiness, subset-aware selection and extended saved appearances. Final activation has metadata/appearance/timeline rollback if it fails. Saving while an import or lazy mode build is active cancels construction before serialization; the import save guard closes a gap encountered in this work.
- `transfer.py` and `shader_transfer.py`: float64 reference/colour conversion and normalized shader conversions with fixed export-derived logarithmic offsets. Small-argument polynomial evaluation avoids cancellation in exp(x)-1 and log(1+x). Matching encoding paths are connected directly, preserving the previous calculation and avoiding unused transfer work in the neutral shader. Live adjustments update the shared group, not slice images or meshes. Appearance groups upgrade to version 3; old saved viewers start linked with the export's log choice.

Live transfers remain limited to the clipped 16-bit scalar images. They cannot recover discarded samples or restore precision in very narrow ranges. The export-zero mask and fixed negative-log offset retain their previously accepted semantics. Very extreme/non-representable logarithmic export bounds remain unsupported. No maximum-cube, broader FITS/HDU, portability or cache-pruning changes were made.

## Validation actually run

All new evidence is in `../work/viewer-checks/advanced/`. Earlier evidence and the legacy reference were preserved. `baseline/` captures the viewer source before this work.

| Check | Evidence / result |
| --- | --- |
| Scientific sampling/export/cache | `science.json`: M33 analytical counts, non-spectral shortest axis, one-element/oversized factors, invalid factors, actual two-worker dense and serial sparse tiny-cube exports, exact PNG array/orientation comparisons, dense-to-sparse reuse, corrupt/missing coverage, changed identity/bounds, incompatible encoding and actual version-1 cache compatibility. |
| Float64 transfer reference | Same report: largest error 2.57e-10 against an independently decoded quantized reference, including negative/zero minima, small spans and large positive baselines. |
| M33 Blender lifecycle | `blender.json`: partial imports, export-only with companions, import-only without any worker, live changes without scalar/geometry rebuild, both mode orders, retained original positions, material reversal, cancellation/failure, independent mode settings, sparse save/reopen and old 2D viewer upgrade. |
| Eevee renders | `renders/checks.json`: 20 ramp renders. Neutral linked output was pixel-identical to the preserved shader. Six conversion cases included both encoding directions, negative minima and small spans. Maximum measured RGB/alpha error was below 0.000488; independent colour changes left alpha pixel-identical. Companion PNGs differed from equivalent opaque renders by at most one 8-bit count; opaque alpha was exactly 1. |
| Boundary/failure checks | `edges.json`: one imported projection with one retained image in both modes; save during staged import; injected final-activation rollback; actual pool cancellation with zero owned processes before closing its job object; malformed exporter indices rejected without replacement. |
| Visible GUI | `gui.json`: M33 native playback, orbit-driven sparse projection switching during playback and mode changes; one NGC2903 XZ export/import at sparse factor 4, giving 69 slices; live transfer changes without rebuilding its object; one-projection selection; all four native shading values and preservation through configuration/framing. No FPS benchmark or full NGC2903 reload. |
| Visual inspection | `M33-advanced-3D-ui.png`, `M33-advanced-2D-ui.png`, `NGC2903-advanced-XZ-ui.png` and `Advanced-options-ui.png`; expanded panels use scrolling. GUI interaction was driven by Blender timers/operators, not a claim about mouse-drag responsiveness. |
| Basic integrity | Viewer/check scripts compile; registration/unregistration passed. The real master blend hash matched the pre-test disposable copy (`b307d7f9...f9529aa`). |

The first M33 resource assertion incorrectly counted the legitimate new palette lookup image as a data-image rebuild. The check was corrected to count scalar images separately and passed. No implementation change was needed for that failed assertion.

### GUI preference incident

The first visible check was mistakenly launched without an isolated Blender configuration. On quitting, Blender explicitly reported writing the real `5.2/config/userpref.blend`. No pre-run copy/hash exists, so whether individual preference values changed cannot be established, and no speculative restoration was attempted. The existing startup also assigns texture timeout as a session preference; the precise cause of the automatic save was not isolated. This is not evidence that global preferences were preserved during that first run.

The subsequent panel check used `isolated-user/` via process-local `BLENDER_USER_RESOURCES`. Its preference write went only to that isolated directory. `isolated-ui.json` records the real preference hash, also verified unchanged after process exit. Future automated GUI checks must use isolated configuration paths. No system Python, PATH, file associations or installation changes were made.

## Next action

Rhys's interactive acceptance of the controls and display behaviour, particularly live log/range adjustments on larger data. Performance beyond the bounded NGC2903 check is unmeasured. Stretching, opacity compensation, full-range image storage and later visualization features remain outside this delivery.
