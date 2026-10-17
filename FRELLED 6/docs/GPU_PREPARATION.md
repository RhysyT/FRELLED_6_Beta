# GPU preparation on import

Implemented 12 September 2026. Restart using the existing launcher. The accepted basic viewer is Phase 1, Stage 2 in the revised [Roadmap](../../Roadmap.md); this is a small completion refinement, not the start of advanced volumetric migration.

## Behaviour and implementation

Successful imports now prepare their GPU resources before reporting Loaded:

1. During staged construction, `gpu_preparation.textures` uploads newly created scalar/palette/control images through `gpu.texture.from_image`, which shares Blender's image texture cache. Batches of eight yield back to the existing loader, with brief progress. Cancellation during this stage removes staging and retains the previous dataset.
2. After activation, `gpu_preparation.views` briefly displays each imported projection twice in the real viewport. The first pass starts shader work; the second submits the prepared projections. A final redraw restores the original view. This bounded, synchronous step precedes the Loaded message; it is not a new cancellable import transaction after activation.

View direction, perspective/camera mode, zoom, location, selected projection, original material-slot ordering, timeline frame, remembered slices, shading and separate appearances are retained. The preparation never calls the 2D projection/frame-navigation path, so the temporary displays use their quads' existing retained slices. It does not import excluded projections or preload every 2D playback frame. First-time construction of the other viewing mode receives the same preparation; returning to an already constructed mode does not repeat it. Shared scalar images already present in the first mode are not re-uploaded in slow batches merely because another mode is constructed.

Export-only and percentile operations have no construction/preparation step. Background Blender and windows without a 3D viewport skip GPU work. Hidden FITS data and Plain surface/Wireframe displays retain their visibility/shading: textures can be prepared, but visible cycling is skipped. Native cycling applies to the existing Eevee Full data/Fully rendered path; other render engines are left alone. The primary viewport in the first matching window is used.

The loader's existing short messages include Preparing GPU textures and Preparing GPU view. Detailed elapsed times and optional preparation failures go to the console. Blender's native redraw operator also prints timing lines prefixed Warning; these are timing diagnostics, not failed imports, and the console now identifies them as such. Expected GPU/upload/draw failures are caught so normal loading/viewing can continue. A redraw re-entry guard prevents nested viewport drawing from re-entering the loader timer. Restoration runs even when a draw fails.

Source: new `viewer/gpu_preparation.py`; small hooks in `geometry.py`, `jobs.py`, `modes.py` and `runtime.py`. Scalar encoding, palettes, transfer math, sampling, external conversion and the master blend are unchanged.

## Why include real viewport draws?

The installed Blender 5.2.1 API confirms that `gpu.texture.from_image` returns the texture shared with Blender. Direct uploading worked, but did not prepare all shader/viewport state. A 64 × 64 offscreen draw for each projection also left first-viewport work. Two short passes in the real viewport were more effective. These are bounded comparisons, not a rerun of steady-orbit FPS benchmarks.

Fresh-process M33 comparisons used 135 scalar images (40 XY, 45 XZ, 50 ZY) plus the small appearance texture at 1250 × 950. The final cold/cycle/production comparisons use the accepted rendering defaults. Initial direct-upload exploratory runs used factory defaults and are not a matched performance claim.

- Without preparation, the first submitted draws included a 258 ms initial draw and delayed work of approximately 147–337 ms on subsequent revisits. Some early draws returned while shader work was still pending; a single fast first draw did not establish readiness.
- An exploratory upload plus native-cycle pass took about 1.1 s and left most following draws around 14 ms, with a 48 ms first restoration-related draw.
- The integrated implementation adds that restoration redraw before Loaded. In the final fresh-process check, texture upload took 0.26 s and native preparation 0.85 s. The first post-Loaded XY/XZ/ZY update/redraws were **10.6 / 14.1 / 13.6 ms** (`production.json`). A later sample was 24.6 ms; zero stutter is not claimed.
- In the actual timer-driven GUI check, texture preparation took 0.91 s including yields, followed by 0.64 s of native preparation. Preparing opaque 2D afterward required only its new control texture (0.05 s), plus 0.06 s for its native draws.

## Validation and evidence

Outputs: [`work/viewer-checks/gpu-preparation/`](../work/viewer-checks/gpu-preparation/). Scripts: `tools/check_gpu_upload.py`, `check_gpu_preparation_gui.py`, `check_gpu_guards.py`, `check_gpu_lifecycle.py`.

- **GUI checks passed** (`gui.json`): three imported projections in 3D, first 2D construction, single-projection 2D replacement; exact expected draw sequence for each (two passes plus restoration); view direction/zoom/perspective/shading, frame/remembered slices, projection and appearances unchanged afterward. Cancellation during GPU upload retained the preceding dataset and resource counts. An injected draw failure returned without propagating and restored state. Hidden/plain displays were unchanged; the resulting subset saved successfully.
- **Guard/fallback checks passed** (`guards.json`): headless work skipped; a nested timer could not re-enter the loader; an injected texture-upload failure was logged and returned cleanly.
- **Existing lifecycle scenarios passed with the new hooks** (`lifecycle.json`): import-only, export-only, modes, visibility, unrelated objects, live controls, cancellation cleanup, missing-image recovery and packed save/reopen. Background checks do not establish GPU performance.
- Source compilation and registration passed. GUI checks used disposable scenes and isolated preferences. The supplied FITS data and master blend were preserved. No NGC2903 benchmark, new scientific remapping comparison or release-packaging work was run.

GPU preparation is best effort: different hardware, larger cubes, shader variants and driver memory pressure can still cause later work or eviction. Merely reopening an existing populated `.blend` does not automatically repeat the import pass; Load data and first construction of another mode are the triggers. Subsequent palette/log/render-engine changes may also require new shader work. Rhys's ordinary-use feedback is the next check.
